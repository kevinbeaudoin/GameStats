---
name: tag-game-audio
description: >-
  Extract first-pass hockey game events (shots, scoring chances, faceoffs,
  impactful turnovers, penalties, goals, and on-ice players) directly from a
  YouTube game video's French commentary and rink audio (whistles, crowd
  reactions) and output an Editor.html-ready GameStats JSON file. Use this
  skill when the user wants to auto-tag a hockey game from a YouTube URL or
  local audio file.
---

# Tag Hockey Game from Audio (`tag-game-audio`)

Generate a first-pass `Editor.html`-compatible `.json` event file by listening directly to 3-minute audio chunks of a hockey game (French parent commentary + whistles + crowd reactions).

## Prerequisites

- `yt-dlp`, `ffmpeg`, and `ffprobe` installed (e.g. `brew install yt-dlp ffmpeg` on macOS, or on `PATH` on Windows).
- Local `roster.js` in the repository root (copy from `roster.example.js`; supports optional `aliases: ['Nickname']` and `role: 'G'|'D'|'F'`).

## Workflow

### 1. Gather Game Info
Confirm (or infer from the user's request or uploaded screenshots):
- **YouTube URL** (or path to an already-downloaded `.mp3`)
- **Game Date** (`YYYY-MM-DD`)
- **Opponent / Game Title** (e.g. `vs Tigers`, `vs Bears`)
- **Our Team Name / Aliases** (optional — if the commentary refers to your team by a specific name or nickname)
- **Optional Box-Score Screenshots:** If the user uploads league summary screenshots (*Sommaire des buts*, *Pénalités*, *Feuille de pointage*), extract the goals (period, clock time, scorer, assists), penalties (period, clock time, team, player, infraction), and dressed players, and include a concise box-score reference block in every chunk subagent prompt. Treat it as a **cross-check guide**, not absolute truth—trust the audio for exact video timestamps and play context, and flag any discrepancies (e.g., an assist heard on audio but missing from the box score) in the final handoff.
- **Optional range** (`--start-sec` / `--end-sec`) if tagging a single period or test segment.

Choose a temporary working directory inside the repo under `tmp_audio/<video_id>/` (gitignored so `.mp3` files are never committed and easy to spot and clean up).

### 2. Download Audio (Skip if using a local `.mp3`)
Run `yt-dlp` as its own standalone command (it needs network access):
```bash
yt-dlp -f "bestaudio[protocol*=m3u8]/bestaudio[ext=m4a]/bestaudio" -x --audio-format mp3 --audio-quality 5 -o "tmp_audio/<video_id>/game.%(ext)s" "<YOUTUBE_URL>"
```
*(On macOS if `yt-dlp` is not on default PATH, use `/opt/homebrew/bin/yt-dlp` with `--ffmpeg-location /opt/homebrew/bin`.)*

### 3. Slice into 3-Minute Overlapping Chunks & Load Roster
Run [prepare_audio.py](./scripts/prepare_audio.py) (runs offline; decodes to PCM WAV once for sample-accurate slicing without VBR MP3 seek drift):
```bash
python3 .agents/skills/tag-game-audio/scripts/prepare_audio.py \
  --audio "tmp_audio/<video_id>/game.mp3" \
  --out-dir "tmp_audio/<video_id>" \
  --roster roster.js
```
*(Add `--start-sec` / `--end-sec` for a partial run.)*

Read `tmp_audio/<video_id>/manifest.json` to get `roster_prompt` and the list of `chunks`.

### 4. Tag Chunks in Parallel with Audio Subagents
Launch `research` subagents in parallel (batches of 4–6 chunks at a time). Each subagent MUST:
1. Call `read_file` on its single chunk `.mp3` with `AudioOptions: {"StartTime": 0, "EndTime": <duration_ms>}`.
2. Convert every event timestamp to full-video seconds: `time = <start_sec> + clip_seconds`.
3. Return **strict JSON**:
```json
{
  "period_cues": [{"time": 647, "period": "P1", "cue": "début première période"}],
  "lines_announced": [{"time": 660, "offense": ["#10", "#14", "#22"], "defense": ["#4", "#7"]}],
  "events": [
    {
      "time": 647,
      "period": "P1",
      "team": "Us",
      "player": "#10",
      "type": "Faceoff",
      "detail": "Win",
      "strength": "",
      "scoringChance": false,
      "assists": [],
      "onIce": [],
      "note": "Mise au jeu remportée par le #10"
    }
  ]
}
```
If a chunk is pure warmup or intermission with no game play, return `{"period_cues": [], "lines_announced": [], "events": []}`.

#### Domain Rules to Include in Every Subagent Prompt
- **Teams:** Our team is `team: "Us"` (include the team name/nicknames provided by the user if any). The opponent is `<GAME_TITLE>` (`team: "Opponent"`, `player: "Opp"`).
- **Roster & Nicknames:** Paste `roster_prompt` from `manifest.json`. Always map any player nicknames listed in `roster_prompt` (from `roster.js` `aliases`) to their `#NN` jersey number.
- **Line Structure:** Track announced line changes (`lines_announced`) — defense pairings and forward lines often stay together and change together — to:
  - Fill `onIce` (up to 5 skaters) on goals (`type: "Shot"` with `detail: "Goal"`, or `type: "Goal"`).
  - Infer the likely center on faceoffs if the center isn't named explicitly (the same centers typically take faceoffs for their lines).
- **Timestamp Accuracy:** Timestamp the **onset** of the play/whistle/crowd reaction rather than the end of the commentator's sentence (commentary lags play by 1–2s).
- **Faceoffs:** Listen carefully for **whistles + stoppages + faceoff drops**, including **every period-opening faceoff** (always log it in `events` as well as `period_cues`, even if commentators are talking over the drop). Log `Faceoff` (`Win` / `Loss` from Us perspective). Do not assign the faceoff to a winger or defenseman just because they are the first player named touching the puck after the drop — attribute it to the trio's center (or `player: "Team"` if unsure) and explain in `note`.
- **Shots & Scoring Chances:** Log all shots (`Goal`, `Goalie Save`, `Blocked (Def)`, `Missed`). Set `scoringChance: true` whenever **crowd gasps/cheers or commentator urgency/excitement** (*"Oh! Bel arrêt!"*, *"Devant le but!"*, *"2 contre 1!"*, *"Quelle chance!"*, breakaway/rebound) signals a dangerous chance. Track `strength` (`EV`, `PP`, `PK`) when penalties/power plays are mentioned.
- **Impactful Turnovers Only:** Do **not** tag routine loose-puck pickups or normal passes. Tag `Giveaway` when a player loses the puck triggering a commentator/crowd reaction, makes a bad pass under pressure, or falls on the ice creating an odd-man rush (2-on-1 / 3-on-1). Tag `Takeaway` for clean steals/interceptions that break up a rush or launch a counter-attack.
- **Unattributed Key Moments:** If a loud crowd reaction, gasp, or big play happens without a player named, still log it (`player: "Team"` for Us or `"Opp"` for Opponent) with the audio cue in `note` so the user can inspect it in `Editor.html`.
- **Notes in French:** Write every `note` concisely in natural **French** (no English descriptions), since parents and players consume the event log in French via `Viewer.html` and Google Sheets (e.g., `#10 perd la rondelle, provoquant une contre-attaque (« Back! Back! »)`).
- **Arena PA Announcements:** Note any PA announcements of goals (scorer + assists) or penalties in `period_cues` so official scorers/assists announced in a later chunk can be cross-checked before merging.

Save each subagent's JSON output to its `result_file` (`results/chunk_XX.json`).

### 5. Merge, Deduplicate & Validate into `Editor.html` JSON
Before merging:
1. Review `period_cues` across chunks so period transitions (`P1` → `P2` → `P3` → `OT`) are consistent.
2. Cross-check any arena PA goal/penalty announcements from later chunks and update the corresponding goal's `player` / `assists` if the PA corrected the live commentary guess.

Run [merge_events.py](./scripts/merge_events.py):
```bash
python3 .agents/skills/tag-game-audio/scripts/merge_events.py \
  --results-dir "tmp_audio/<video_id>/results" \
  --roster roster.js \
  --url "<YOUTUBE_URL>" \
  --date "<YYYY-MM-DD>" \
  --title "<GAME_TITLE>" \
  --out "games/<YYYY-MM-DD>_<SLUG>_ai.json"
```

### 6. Verify, Clean Up & Hand Off
1. Confirm the script output reports valid period counts, event counts, scoring chances, and goals (and compare against the optional box-score screenshots if provided, noting any assist/scorer differences to double-check visually).
2. Delete the temporary audio folder (`rm -rf tmp_audio/<video_id>`) so large `.mp3` files don't sit on disk (unless the user asked to keep them for re-runs).
3. Tell the user the path to the generated `.json` file and remind them they can open it directly in `Editor.html` via **📂 Open JSON** to place 2D shot dots (`x`, `y`) and review `[AI]`-tagged moments.

