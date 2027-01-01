#!/usr/bin/env python3
"""Slice a game MP3 into overlapping chunks and parse roster.js into manifest.json.

Standard library only (Python 3.9+). Runs offline inside the sandbox once the
MP3 has been downloaded via yt-dlp.
"""

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional


def find_bin(name: str) -> str:
    """Locate an executable on PATH or common macOS Homebrew locations."""
    found = shutil.which(name)
    if found:
        return found
    for prefix in ("/opt/homebrew/bin", "/usr/local/bin"):
        candidate = os.path.join(prefix, name)
        if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate
    sys.exit(f"ERROR: Could not find '{name}' on PATH or in /opt/homebrew/bin.")


def parse_roster_js(roster_path: Path) -> List[Dict[str, object]]:
    """Parse window.TEAM_ROSTER from roster.js without needing Node."""
    if not roster_path.exists():
        return []
    raw = roster_path.read_text(encoding="utf-8")
    # Extract object literals inside window.TEAM_ROSTER = [ ... ];
    m = re.search(r"window\.TEAM_ROSTER\s*=\s*\[(.*?)\];", raw, re.DOTALL)
    if not m:
        return []
    body = m.group(1)
    players: List[Dict[str, object]] = []
    for obj_match in re.finditer(r"\{([^}]+)\}", body):
        obj_text = obj_match.group(1)
        num_m = re.search(r"number\s*:\s*['\"]([^'\"]+)['\"]", obj_text)
        name_m = re.search(r"name\s*:\s*['\"]([^'\"]+)['\"]", obj_text)
        role_m = re.search(r"role\s*:\s*['\"]([^'\"]+)['\"]", obj_text)
        aliases_m = re.search(r"aliases\s*:\s*\[([^\]]*)\]", obj_text)
        if not num_m:
            continue
        aliases: List[str] = []
        if aliases_m:
            aliases = re.findall(r"['\"]([^'\"]+)['\"]", aliases_m.group(1))
        entry: Dict[str, object] = {
            "number": num_m.group(1),
            "name": name_m.group(1) if name_m else "",
        }
        if role_m:
            entry["role"] = role_m.group(1)
        if aliases:
            entry["aliases"] = aliases
        players.append(entry)
    return players


def format_roster_prompt(players: List[Dict[str, object]]) -> str:
    """Format roster entries into a compact prompt block for audio subagents."""
    lines = []
    for p in players:
        parts = [f"- {p['number']} {p['name']}"]
        extras = []
        if p.get("role") == "G":
            extras.append("Goalie")
        elif p.get("role"):
            extras.append(str(p["role"]))
        if p.get("aliases"):
            extras.append("nicknames: " + ", ".join(p["aliases"]))  # type: ignore[arg-type]
        if extras:
            parts.append(f"({'; '.join(extras)})")
        lines.append(" ".join(parts))
    return "\n".join(lines)


def get_duration_sec(ffprobe: str, audio_path: Path) -> float:
    cmd = [
        ffprobe,
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(audio_path),
    ]
    out = subprocess.check_output(cmd, text=True).strip()
    return float(out)


def fmt_mmss(sec: int) -> str:
    return f"{sec // 60:02d}:{sec % 60:02d}"


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare overlapping MP3 chunks for GameStats audio tagging.")
    parser.add_argument("--audio", required=True, help="Path to downloaded game .mp3 file")
    parser.add_argument("--out-dir", required=True, help="Directory to write chunks and manifest.json")
    parser.add_argument("--roster", default="roster.js", help="Path to roster.js")
    parser.add_argument("--chunk-sec", type=int, default=180, help="Chunk length in seconds (default: 180 = 3 min)")
    parser.add_argument("--overlap-sec", type=int, default=10, help="Overlap between chunks in seconds (default: 10)")
    parser.add_argument("--start-sec", type=int, default=0, help="Optional start offset in seconds")
    parser.add_argument("--end-sec", type=int, default=0, help="Optional end time in seconds (0 = full audio)")
    args = parser.parse_args()

    audio_path = Path(args.audio).resolve()
    if not audio_path.exists():
        sys.exit(f"ERROR: Audio file not found: {audio_path}")

    out_dir = Path(args.out_dir).resolve()
    chunks_dir = out_dir / "chunks"
    results_dir = out_dir / "results"
    chunks_dir.mkdir(parents=True, exist_ok=True)
    results_dir.mkdir(parents=True, exist_ok=True)

    ffmpeg = find_bin("ffmpeg")
    ffprobe = find_bin("ffprobe")

    total_duration = get_duration_sec(ffprobe, audio_path)
    start_bound = max(0, args.start_sec)
    end_bound = int(math.ceil(total_duration)) if args.end_sec <= 0 else min(args.end_sec, int(math.ceil(total_duration)))

    if end_bound <= start_bound:
        sys.exit(f"ERROR: Invalid range {start_bound}s..{end_bound}s (total duration {total_duration:.1f}s)")

    step = max(30, args.chunk_sec - args.overlap_sec)
    chunks = []
    cur = start_bound
    idx = 1

    # Decode to uncompressed mono 16 kHz PCM WAV once so every chunk seek is
    # 100% sample-accurate (avoids VBR MP3 fast-seek drift late in long games).
    pcm_wav = out_dir / "_pcm_16k.wav"
    try:
        subprocess.check_call(
            [
                ffmpeg,
                "-y",
                "-v",
                "error",
                "-i",
                str(audio_path),
                "-vn",
                "-ac",
                "1",
                "-ar",
                "16000",
                "-c:a",
                "pcm_s16le",
                str(pcm_wav),
            ]
        )

        while cur < end_bound:
            c_end = min(cur + args.chunk_sec, end_bound)
            c_dur = c_end - cur
            chunk_file = chunks_dir / f"chunk_{idx:02d}_{cur}_{c_end}.mp3"
            cmd = [
                ffmpeg,
                "-y",
                "-v",
                "error",
                "-ss",
                str(cur),
                "-i",
                str(pcm_wav),
                "-t",
                str(c_dur),
                "-c:a",
                "libmp3lame",
                "-b:a",
                "48k",
                str(chunk_file),
            ]
            subprocess.check_call(cmd)
            chunks.append(
                {
                    "index": idx,
                    "file": str(chunk_file),
                    "result_file": str(results_dir / f"chunk_{idx:02d}.json"),
                    "start_sec": cur,
                    "end_sec": c_end,
                    "duration_ms": c_dur * 1000,
                    "label": f"{fmt_mmss(cur)}-{fmt_mmss(c_end)}",
                }
            )
            if c_end >= end_bound:
                break
            cur += step
            idx += 1
    finally:
        if pcm_wav.exists():
            pcm_wav.unlink()

    roster_path = Path(args.roster)
    players = parse_roster_js(roster_path)

    manifest = {
        "audio": str(audio_path),
        "total_duration_sec": round(total_duration, 1),
        "range": {"start_sec": start_bound, "end_sec": end_bound},
        "chunk_sec": args.chunk_sec,
        "overlap_sec": args.overlap_sec,
        "roster": players,
        "roster_prompt": format_roster_prompt(players),
        "chunks": chunks,
    }

    manifest_path = out_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"Prepared {len(chunks)} chunks ({fmt_mmss(start_bound)} to {fmt_mmss(end_bound)}, total audio {fmt_mmss(int(total_duration))})")
    print(f"Roster loaded: {len(players)} players from {roster_path}")
    print(f"Manifest: {manifest_path}")
    for c in chunks:
        print(f"  [{c['index']:02d}] {c['label']} ({c['start_sec']}s..{c['end_sec']}s) -> {c['file']}")


if __name__ == "__main__":
    main()

