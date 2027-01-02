#!/usr/bin/env python3
"""Merge per-chunk AI event JSON files into an Editor.html-ready GameStats JSON.

Standard library only (Python 3.9+).
"""

import argparse
import glob
import json
import sys
import uuid
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Reuse roster parser from prepare_audio.py
SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from prepare_audio import parse_roster_js  # noqa: E402

VALID_PERIODS = {"P1", "P2", "P3", "OT"}
VALID_DETAILS = {
    "Shot": {"Goal", "Goalie Save", "Blocked (Def)", "Missed"},
    "Faceoff": {"Win", "Loss"},
    "Turnover": {"Giveaway", "Takeaway"},
    "Penalty": {"2 min", "4 min", "5 min", "10 min"},
    "Goal": {"Goal For (+)", "Goal Against (-)"},
}
DEFAULT_DETAIL = {
    "Shot": "Goalie Save",
    "Faceoff": "Loss",
    "Turnover": "Giveaway",
    "Penalty": "2 min",
    "Goal": "Goal For (+)",
}
VALID_STRENGTH = {"EV", "PP", "PK"}


def load_chunk_events(results_dir: Path) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Load all chunk_*.json files. Supports either a JSON list or {events, period_cues}."""
    events: List[Dict[str, Any]] = []
    period_cues: List[Dict[str, Any]] = []
    files = sorted(glob.glob(str(results_dir / "chunk_*.json")))
    if not files:
        sys.exit(f"ERROR: No chunk_*.json files found in {results_dir}")
    for fpath in files:
        raw = json.loads(Path(fpath).read_text(encoding="utf-8"))
        if isinstance(raw, list):
            events.extend(raw)
        elif isinstance(raw, dict):
            events.extend(raw.get("events", []))
            period_cues.extend(raw.get("period_cues", []))
    return events, period_cues


def infer_period(time_sec: int, raw_period: Any, period_cues: List[Dict[str, Any]], last_period: str) -> str:
    if isinstance(raw_period, str) and raw_period.upper() in VALID_PERIODS:
        return raw_period.upper()
    # Fall back to latest period cue at or before time_sec
    best = None
    for cue in period_cues:
        t = cue.get("time")
        p = str(cue.get("period", "")).upper()
        if isinstance(t, (int, float)) and t <= time_sec and p in VALID_PERIODS:
            if best is None or t > best[0]:
                best = (t, p)
    if best:
        return best[1]
    return last_period


def normalize_player(raw_player: Any, team: str, valid_numbers: set) -> str:
    if team == "Opponent":
        return "Opp"
    s = str(raw_player or "").strip()
    if s in valid_numbers:
        return s
    if s.isdigit() and f"#{s}" in valid_numbers:
        return f"#{s}"
    # Handle strings like "#10 Player One"
    first_tok = s.split()[0] if s else ""
    if first_tok in valid_numbers:
        return first_tok
    return "Team"


def normalize_list(raw_list: Any, valid_numbers: set) -> List[str]:
    if not isinstance(raw_list, list):
        return []
    out = []
    for item in raw_list:
        s = str(item or "").strip()
        if s.isdigit():
            s = f"#{s}"
        if s in valid_numbers and s not in out:
            out.append(s)
    return out


def normalize_event(
    raw: Dict[str, Any],
    valid_numbers: set,
    period_cues: List[Dict[str, Any]],
    last_period: str,
) -> Optional[Dict[str, Any]]:
    ev_type = str(raw.get("type", "")).strip()
    detail = str(raw.get("detail") or raw.get("result") or raw.get("outcome") or "").strip()
    if ev_type in ("Takeaway", "Giveaway"):
        detail = ev_type
        ev_type = "Turnover"
    if ev_type not in VALID_DETAILS:
        return None

    try:
        time_sec = max(0, int(round(float(raw.get("time", 0)))))
    except (TypeError, ValueError):
        return None

    team = "Opponent" if str(raw.get("team", "")).strip().lower() in ("opponent", "opp") else "Us"
    player = normalize_player(raw.get("player"), team, valid_numbers)

    if detail not in VALID_DETAILS[ev_type]:
        detail = DEFAULT_DETAIL[ev_type]

    period = infer_period(time_sec, raw.get("period"), period_cues, last_period)

    is_shot_or_goal = ev_type in ("Shot", "Goal")
    raw_strength = str(raw.get("strength", "EV")).strip().upper()
    strength = raw_strength if (is_shot_or_goal and raw_strength in VALID_STRENGTH) else ("EV" if is_shot_or_goal else "")

    scoring_chance = bool(raw.get("scoringChance", False)) if ev_type == "Shot" else False
    is_goal = ev_type == "Goal" or (ev_type == "Shot" and detail == "Goal")

    raw_assists = raw.get("assists")
    if raw_assists is None and raw.get("assist"):
        raw_assists = [raw.get("assist")] if isinstance(raw.get("assist"), str) else raw.get("assist")
    assists = normalize_list(raw_assists, valid_numbers)[:2] if (is_goal and team == "Us") else []
    on_ice = normalize_list(raw.get("onIce"), valid_numbers) if is_goal else []

    note = str(raw.get("note", "")).strip()
    if note and not note.startswith("[AI]"):
        note = f"[AI] {note}"
    elif not note:
        note = "[AI]"

    return {
        "id": str(uuid.uuid4()),
        "period": period,
        "time": time_sec,
        "team": team,
        "player": player,
        "type": ev_type,
        "detail": detail,
        "strength": strength,
        "scoringChance": scoring_chance,
        "x": None,
        "y": None,
        "assists": assists,
        "onIce": on_ice,
        "note": note,
    }


def richness_score(ev: Dict[str, Any]) -> int:
    """Prefer the richer event when deduplicating across chunk overlaps."""
    score = 0
    if ev["player"] not in ("Team", ""):
        score += 3
    if ev["scoringChance"]:
        score += 2
    if ev["onIce"]:
        score += 2
    if ev["assists"]:
        score += 1
    score += min(len(ev["note"]), 80) // 20
    return score


def deduplicate(events: List[Dict[str, Any]], dedup_sec: int) -> List[Dict[str, Any]]:
    """Remove duplicate events caused by chunk overlap windows."""
    if not events:
        return []
    events.sort(key=lambda e: e["time"])
    merged: List[Dict[str, Any]] = []
    for ev in events:
        dup_idx = None
        for i in range(len(merged) - 1, -1, -1):
            prev = merged[i]
            if ev["time"] - prev["time"] > dedup_sec:
                break
            if prev["type"] == ev["type"] and prev["team"] == ev["team"]:
                # Same detail, or same player on same type within dedup window
                if prev["detail"] == ev["detail"] or (
                    prev["player"] == ev["player"] and prev["player"] not in ("Team", "Opp")
                ):
                    dup_idx = i
                    break
        if dup_idx is not None:
            if richness_score(ev) > richness_score(merged[dup_idx]):
                merged[dup_idx] = ev
        else:
            merged.append(ev)
    return merged


def fmt_mmss(sec: int) -> str:
    return f"{sec // 60:02d}:{sec % 60:02d}"


def main() -> None:
    parser = argparse.ArgumentParser(description="Merge chunk JSON results into an Editor.html GameStats file.")
    parser.add_argument("--results-dir", required=True, help="Directory containing chunk_*.json files")
    parser.add_argument("--roster", default="roster.js", help="Path to roster.js")
    parser.add_argument("--url", required=True, help="YouTube URL for the game")
    parser.add_argument("--date", required=True, help="Game date (YYYY-MM-DD)")
    parser.add_argument("--title", required=True, help="Game title (e.g. 'vs Tigers')")
    parser.add_argument("--out", required=True, help="Output .json file path (e.g. games/2026-10-15_vs_Tigers_ai.json)")
    parser.add_argument("--dedup-sec", type=int, default=6, help="Overlap deduplication window in seconds (default: 6)")
    args = parser.parse_args()

    players = parse_roster_js(Path(args.roster))
    roster_numbers = [str(p["number"]) for p in players]
    player_names = {str(p["number"]): str(p["name"]) for p in players if p.get("name")}
    valid_numbers = set(roster_numbers)

    raw_events, period_cues = load_chunk_events(Path(args.results_dir))
    # Sort raw events chronologically before period propagation
    raw_events.sort(key=lambda e: float(e.get("time", 0)) if isinstance(e.get("time"), (int, float)) else 0)

    normalized: List[Dict[str, Any]] = []
    last_period = "P1"
    for raw in raw_events:
        ev = normalize_event(raw, valid_numbers, period_cues, last_period)
        if ev:
            last_period = ev["period"]
            normalized.append(ev)

    deduped = deduplicate(normalized, args.dedup_sec)
    last_time = deduped[-1]["time"] if deduped else 0
    last_period_val = deduped[-1]["period"] if deduped else "P1"

    game_json = {
        "gameDate": args.date,
        "gameTitle": args.title,
        "ytUrl": args.url,
        "period": last_period_val,
        "lastTime": last_time,
        "roster": roster_numbers,
        "playerNames": player_names,
        "events": deduped,
    }

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(game_json, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Print summary
    by_period = Counter(e["period"] for e in deduped)
    by_type = Counter(e["type"] for e in deduped)
    sc_count = sum(1 for e in deduped if e["scoringChance"])
    team_unattr = sum(1 for e in deduped if e["team"] == "Us" and e["player"] == "Team")
    goals = [e for e in deduped if e["type"] == "Goal" or e["detail"] == "Goal"]

    print(f"Wrote {len(deduped)} events (deduped from {len(normalized)}) -> {out_path}")
    print(f"  By period : {dict(by_period)}")
    print(f"  By type   : {dict(by_type)}")
    print(f"  Scoring chances: {sc_count} | Unattributed Us moments ('Team'): {team_unattr}")
    if goals:
        print("  Goals:")
        for g in goals:
            print(
                f"    {g['period']} {fmt_mmss(g['time'])} | {g['team']} {g['player']} ({g['strength']}) "
                f"assists={g['assists']} onIce={g['onIce']} | {g['note']}"
            )


if __name__ == "__main__":
    main()

