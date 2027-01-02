# Hockey Stat & 2D Shot Map Tracker

A lightweight, browser-based video tagging and game review suite for tracking hockey stats, 2D offensive-zone shot maps, `+/-`, and timestamped YouTube video clips—designed to paste directly into a multi-game Google Sheet.

## Files in This Repo

| File | Purpose |
| --- | --- |
| `Editor.html` | **Tagging & Editing Workspace.** Full-size video stage with streamlined top-right popups for logging Shots (with 2D half-rink), Faceoffs, Turnovers, and Goals (`+/-`), plus Undo, Event Editing, JSON/CSV backup, and one-click Google Sheets copy. |
| `Viewer.html` | **Read-Only Game Viewer.** Safe to share with coaches, players, and parents. Loads any `.json` or `.csv` exported from `Editor.html` (or pulls the latest auto-saved game from the same browser). Works with inline video or opens YouTube clips directly in an external browser tab (even when opened via `file://`). |
| `roster.example.js` | Template for local `roster.js` (`number` + `name`). Copy to `roster.js` (gitignored so player names stay out of public repos). |
| `index.html` | Landing page linking to `Editor.html` and `Viewer.html` (handy for localhost and GitHub Pages). |
| `package.json` & `server.js` | Zero-dependency Node local server (`npm start` / `npm run viewer`) so embedded YouTube playback works cleanly with no `npm install`. |
| `.agents/skills/tag-game-audio/` | Optional AI agent skill & Python scripts for first-pass auto-tagging from a YouTube game video's audio. |

---

## Prerequisites

### Core App (`Editor.html` & `Viewer.html`)
- **Node.js (LTS)** — runs the zero-dependency local server (`npm start` / `npm run viewer`) with no `npm install` required.
  - *Alternative:* **Python 3** (`python3 -m http.server 8000`), or host statically on GitHub Pages. (`Viewer.html` also works directly via `file://` with no server.)
- **Modern web browser** (Chrome, Safari, Edge, or Firefox).
- **Team roster (optional):** Copy `roster.example.js` to `roster.js` and enter your players' numbers and names (`roster.js` is gitignored so player names stay private).

### Optional: AI Audio Auto-Tagging Skill (`tag-game-audio`)
Required only if you want to generate first-pass event JSONs from YouTube game audio:
- **Python 3.9+** (standard library only — no `pip install` needed).
- **`yt-dlp`** — downloads game audio from YouTube.
- **`ffmpeg` & `ffprobe`** — slices audio into sample-accurate 3-minute chunks.
  - **macOS (Homebrew):** `brew install yt-dlp ffmpeg`
  - **Windows (winget):** `winget install yt-dlp.yt-dlp Gyan.FFmpeg`
  - **Linux (Debian/Ubuntu):** `sudo apt install ffmpeg && pipx install yt-dlp`
- **Local `roster.js`** with your players' jersey numbers, names, and optional `role` (`'G'`, `'D'`, `'F'`) and `aliases` (nicknames heard on commentary).

---

## Quick Start: Tagging a Game (`Editor.html`)

1. **Start the app** (requires Node LTS — no `npm install` needed):
   ```bash
   npm start
   ```
   This starts a zero-dependency local server on `http://localhost:8000` and automatically opens `Editor.html` in your browser so YouTube embeds work without Error 153.
   - *(Alternative: `python3 -m http.server 8000`, or host this repo on GitHub Pages.)*
2. **Set game info** in the top bar: **Date**, **Game Name** (e.g., `vs Tigers`), **Period** (`P1`, `P2`, `P3`, `OT`), and manage your team numbers via **👥 Roster**.
3. **Load your YouTube game video**:
   - Paste your **Unlisted YouTube URL** into the URL box and click **▶ Play YT** (or press `Enter`). Every exported row automatically includes a clickable timestamped YouTube link.
   - The video source bar automatically collapses once your video loads to maximize video size (click **⚙ Video Source** anytime to reopen it and adjust **Lead-in** or **Auto-pause on Action**).
4. **Log events with streamlined top-right popups**:
   - Press any action shortcut (or click its button below the video) to auto-pause and open the top-right modal:
     - **`S` — 🎯 Shot**: Click the 2D half-rink to place the shot, pick **Our Team / Opponent**, choose the outcome (**`1`** Goal, **`2`** Saved, **`3`** Blocked, **`4`** Missed), toggle **`C`** `★ Scoring Chance`, tap the shooter (and on-ice players if Goal), and press **`Enter`** to save & resume.
     - **`F` / `W` / `L` — 🏒 Faceoff**: Pick **`1`** Win or **`2`** Loss, tap the player, press **`Enter`**.
     - **`T` / `K` — 🔄 Turnover**: Pick **`1`** Giveaway or **`2`** Takeaway, tap the player, press **`Enter`**.
     - **`P` — 🟨 Penalty**: Pick **`1`** `2 min`, **`2`** `4 min`, **`3`** `5 min`, or **`4`** `10 min`, tap the player, add the infraction note, press **`Enter`**.
     - **`G` — 🚨 Goal +/-**: Pick **`1`** Goal For (`+1`) or **`2`** Goal Against (`-1`), select **`EV` / `PP` / `PK`**, tap on-ice skaters (leave blank for PP/SH), press **`Enter`**.
   - **Playback & Editing Shortcuts**:
     - `Space` — Play / Pause
     - `←` / `→` — Seek `-3s` / `+3s`
     - `Esc` — Cancel / close active modal (and resume video)
     - `Cmd+Z` / `Ctrl+Z` — Undo last change
   - **Review & Backup**: Scroll below the video for the interactive **2D Shot Map**, **Player Stats Summary**, and **Event Log** (`✏️` to edit any row). Click **💾 JSON** to archive the game or **🖼 PNG** to save the shot map.

---

## Reviewing Games (`Viewer.html`)

`Viewer.html` is **100% standalone** (it includes the team's fallback player names right inside the file, so you can share `Viewer.html` by itself or host it on GitHub Pages) and supports **multi-game season spreadsheets**:

### Option A: Connect Directly to Your Live Google Sheet (Recommended — Works Even on `file://`!)
1. In Google Sheets, click **Share** (top right) → under **General access**, choose **Anyone with the link** → **Viewer**, and click **Copy link** (the normal `https://docs.google.com/spreadsheets/d/.../edit` URL — make sure you're on the `Event Log` tab, or that `Event Log` is Tab 1).
2. *(Optional — Player Names)* Add a tab named **`Roster`** with two columns: **`Player`** (e.g., `#63`) and **`Name`** (e.g., `Player Name`). `Viewer.html` automatically loads names from this tab so you never have to commit player names to a public GitHub repo.
3. Paste your Sheet link into the **📊 Google Sheet** bar at the top of `Viewer.html` and click **⬇ Load Sheet** (or share `Viewer.html?sheet=<YOUR_SHEET_URL>` privately with coaches/parents so it auto-loads with zero setup).
4. Use the **Game Selector** in the top bar to switch between **All Games (Season)** (combined season shot map & totals) or any individual game. Clicking any shot dot or timestamp jumps straight to that specific game's YouTube clip!

### Option B: Local Files (`.json` / `.csv`)
1. Run `npm run viewer` (for inline YouTube playback), **or** double-click `Viewer.html` directly from Finder (no server needed — clips automatically open in an external YouTube tab).
2. Click **📂 Open JSON / CSV** to load any exported game or full spreadsheet CSV, or click **🔄 Latest Editor** to view the latest game auto-saved in `Editor.html` on the same browser.

---

## Using the Google Sheet

`Editor.html` is designed so every game appends cleanly into one master **`Event Log`** tab, while summary tabs automatically calculate season player totals and game-by-game team stats.

### 1. Set Up Your First Game

1. In `Editor.html`, click **📋 Copy w/ Headers** (if a filter is active, you'll be prompted to export **All** events or only the filtered rows).
2. Create a new Google Sheet and rename Sheet 1 to **`Event Log`**.
3. Click cell **`A1`** and paste (`Cmd+V` on Mac, `Ctrl+V` on Windows).
4. **Recommended formatting**:
   - Select **Column `D` (`Time`)** → **Format → Number → Plain text** so Google Sheets does not reinterpret timestamps over 60 minutes (e.g., `65:00`) as hours.
   - Freeze row 1 (**View → Freeze → 1 row**) and turn on filters (**Data → Create a filter**).

### 2. Append Future Games

1. After finishing a new game in `Editor.html`, click **➕ Copy Rows** (omits the header row).
2. In your Google Sheet's **`Event Log`** tab, click the first empty cell in **Column `A`** at the bottom of the table and paste (`Cmd+V` / `Ctrl+V`).
3. Once verified in Google Sheets (and backed up with **💾 JSON**), click **Reset** in `Editor.html` to start the next game while keeping your roster.

---

## Spreadsheet Column Reference

| Col | Header | Example | Description |
| --- | --- | --- | --- |
| `A` | `Date` | `2026-10-15` | Game date (`YYYY-MM-DD`). |
| `B` | `Game` | `vs Tigers` | Game label / opponent name. |
| `C` | `Period` | `P1` | `P1`, `P2`, `P3`, or `OT`. |
| `D` | `Time` | `14:22` | Video timestamp (`MM:SS`). Keep formatted as Plain Text. |
| `E` | `Team` | `Us` | `Us` or `Opponent`. |
| `F` | `Player` | `#63` | Player tag for our team, `Team` for quick `+/-` goals, or `Opp` for opponent events. |
| `G` | `Event` | `Shot` | `Shot`, `Faceoff`, `Turnover`, `Penalty`, or `Goal`. |
| `H` | `Detail` | `Goalie Save` | Outcome (`Goal`, `Goalie Save`, `Blocked (Def)`, `Missed`, `Win`, `Loss`, `Giveaway`, `Takeaway`, `2 min`, `4 min`, `5 min`, `10 min`, `Goal For (+)`, `Goal Against (-)`). |
| `I` | `Scoring Chance` | `Yes` | `Yes` or `No`. |
| `J` | `On Ice (+/-)` | `#20 #45 #63` | Space-separated players on ice for goals. |
| `K` | `X%` | `52.4` | Horizontal rink coordinate (`0` = left boards, `100` = right boards). |
| `L` | `Y%` | `28.6` | Vertical rink coordinate (`0` = behind net / top, `100` = blue line / bottom). |
| `M` | `Notes` | `rebound` | Optional free-text note. |
| `N` | `YouTube Link` | `https://youtu.be/...` | Direct link to the clip with lead-in subtracted. |
| `O` | `Strength` | `PP` | `EV` (Even Strength), `PP` (Power Play), or `PK` (Shorthanded) on shots and goals. |
| `P` | `Assists` | `#84 #62` | Space-separated player numbers (0–2 assists) on Our Team goals. |

---

## Recommended Google Sheets Tabs & Formulas

### Tab 2: `Season Stats` (Player Totals)

Create a new tab named **`Season Stats`**, put the headers below in Row 1, and list each player's number in **Column `A`** starting at `A2` (matching the exact format in the tracker, e.g., `#20`, `#45`, `#63`).

Paste these formulas into **Row 2** and drag down for your roster:

| Col | Header | Formula (Row 2) |
| --- | --- | --- |
| `A` | `Player` | *(Enter `#20`, `#45`, `#63`, etc.)* |
| `B` | `G` | `=COUNTIFS('Event Log'!$E:$E,"Us",'Event Log'!$F:$F,$A2,'Event Log'!$G:$G,"Shot",'Event Log'!$H:$H,"Goal")` |
| `C` | `SOG` | `=COUNTIFS('Event Log'!$E:$E,"Us",'Event Log'!$F:$F,$A2,'Event Log'!$H:$H,"Goal")+COUNTIFS('Event Log'!$E:$E,"Us",'Event Log'!$F:$F,$A2,'Event Log'!$H:$H,"Goalie Save")` |
| `D` | `SH%` | `=IFERROR(B2/C2,0)` *(format as `%`)* |
| `E` | `Blk (D)` | `=COUNTIFS('Event Log'!$E:$E,"Us",'Event Log'!$F:$F,$A2,'Event Log'!$H:$H,"Blocked (Def)")` |
| `F` | `Miss` | `=COUNTIFS('Event Log'!$E:$E,"Us",'Event Log'!$F:$F,$A2,'Event Log'!$H:$H,"Missed")` |
| `G` | `Att` | `=COUNTIFS('Event Log'!$E:$E,"Us",'Event Log'!$F:$F,$A2,'Event Log'!$G:$G,"Shot")` |
| `H` | `SC` | `=COUNTIFS('Event Log'!$E:$E,"Us",'Event Log'!$F:$F,$A2,'Event Log'!$I:$I,"Yes")` |
| `I` | `FOW` | `=COUNTIFS('Event Log'!$E:$E,"Us",'Event Log'!$F:$F,$A2,'Event Log'!$G:$G,"Faceoff",'Event Log'!$H:$H,"Win")` |
| `J` | `FOL` | `=COUNTIFS('Event Log'!$E:$E,"Us",'Event Log'!$F:$F,$A2,'Event Log'!$G:$G,"Faceoff",'Event Log'!$H:$H,"Loss")` |
| `K` | `FO%` | `=IFERROR(I2/(I2+J2),0)` *(format as `%`)* |
| `L` | `GA` | `=COUNTIFS('Event Log'!$E:$E,"Us",'Event Log'!$F:$F,$A2,'Event Log'!$G:$G,"Turnover",'Event Log'!$H:$H,"Giveaway")` |
| `M` | `TK` | `=COUNTIFS('Event Log'!$E:$E,"Us",'Event Log'!$F:$F,$A2,'Event Log'!$G:$G,"Turnover",'Event Log'!$H:$H,"Takeaway")` |
| `N` | `+/-` | `=SUMPRODUCT(('Event Log'!$E$2:$E="Us")*(('Event Log'!$G$2:$G="Goal")+('Event Log'!$H$2:$H="Goal")>0)*ISNUMBER(SEARCH(" "&$A2&" "," "&'Event Log'!$J$2:$J&" ")))-SUMPRODUCT(('Event Log'!$E$2:$E="Opponent")*(('Event Log'!$G$2:$G="Goal")+('Event Log'!$H$2:$H="Goal")>0)*ISNUMBER(SEARCH(" "&$A2&" "," "&'Event Log'!$J$2:$J&" ")))` |
| `O` | `PPG` | `=COUNTIFS('Event Log'!$E:$E,"Us",'Event Log'!$F:$F,$A2,'Event Log'!$G:$G,"Shot",'Event Log'!$H:$H,"Goal",'Event Log'!$O:$O,"PP")` |
| `P` | `PKG` | `=COUNTIFS('Event Log'!$E:$E,"Us",'Event Log'!$F:$F,$A2,'Event Log'!$G:$G,"Shot",'Event Log'!$H:$H,"Goal",'Event Log'!$O:$O,"PK")` |
| `Q` | `PIM` | `=2*COUNTIFS('Event Log'!$E:$E,"Us",'Event Log'!$F:$F,$A2,'Event Log'!$G:$G,"Penalty",'Event Log'!$H:$H,"2 min")+4*COUNTIFS('Event Log'!$E:$E,"Us",'Event Log'!$F:$F,$A2,'Event Log'!$G:$G,"Penalty",'Event Log'!$H:$H,"4 min")+5*COUNTIFS('Event Log'!$E:$E,"Us",'Event Log'!$F:$F,$A2,'Event Log'!$G:$G,"Penalty",'Event Log'!$H:$H,"5 min")+10*COUNTIFS('Event Log'!$E:$E,"Us",'Event Log'!$F:$F,$A2,'Event Log'!$G:$G,"Penalty",'Event Log'!$H:$H,"10 min")` |
| `R` | `A` | `=SUMPRODUCT(('Event Log'!$E$2:$E="Us")*(('Event Log'!$G$2:$G="Goal")+('Event Log'!$H$2:$H="Goal")>0)*ISNUMBER(SEARCH(" "&$A2&" "," "&'Event Log'!$P$2:$P&" ")))` |
| `S` | `PTS` | `=B2+R2` |

> **Why the `+/-` formula pads with spaces:** Searching for `" "&$A2&" "` inside `" "&'Event Log'!$J$2:$J&" "` guarantees `#6` never falsely matches `#63` or `#66`.

---

### Tab 3: `Game Summary` (Team Game-by-Game)

Create a **`Game Summary`** tab to track team totals across the season. Put `=UNIQUE('Event Log'!A2:B)` in cell **`A2`** so each new game appears automatically, then paste these formulas into Row 2 and drag down:

| Col | Header | Formula (Row 2) |
| --- | --- | --- |
| `A` | `Date` | `=UNIQUE('Event Log'!A2:B)` *(fills A and B automatically)* |
| `B` | `Game` | *(auto-filled by A2)* |
| `C` | `GF` | `=IF($A2="","",COUNTIFS('Event Log'!$A:$A,$A2,'Event Log'!$B:$B,$B2,'Event Log'!$E:$E,"Us",'Event Log'!$H:$H,"Goal")+COUNTIFS('Event Log'!$A:$A,$A2,'Event Log'!$B:$B,$B2,'Event Log'!$E:$E,"Us",'Event Log'!$G:$G,"Goal"))` |
| `D` | `GA` | `=IF($A2="","",COUNTIFS('Event Log'!$A:$A,$A2,'Event Log'!$B:$B,$B2,'Event Log'!$E:$E,"Opponent",'Event Log'!$H:$H,"Goal")+COUNTIFS('Event Log'!$A:$A,$A2,'Event Log'!$B:$B,$B2,'Event Log'!$E:$E,"Opponent",'Event Log'!$G:$G,"Goal"))` |
| `E` | `SOG For` | `=IF($A2="","",COUNTIFS('Event Log'!$A:$A,$A2,'Event Log'!$B:$B,$B2,'Event Log'!$E:$E,"Us",'Event Log'!$H:$H,"Goal")+COUNTIFS('Event Log'!$A:$A,$A2,'Event Log'!$B:$B,$B2,'Event Log'!$E:$E,"Us",'Event Log'!$H:$H,"Goalie Save"))` |
| `F` | `SOG Agst` | `=IF($A2="","",COUNTIFS('Event Log'!$A:$A,$A2,'Event Log'!$B:$B,$B2,'Event Log'!$E:$E,"Opponent",'Event Log'!$H:$H,"Goal")+COUNTIFS('Event Log'!$A:$A,$A2,'Event Log'!$B:$B,$B2,'Event Log'!$E:$E,"Opponent",'Event Log'!$H:$H,"Goalie Save"))` |
| `G` | `SC For` | `=IF($A2="","",COUNTIFS('Event Log'!$A:$A,$A2,'Event Log'!$B:$B,$B2,'Event Log'!$E:$E,"Us",'Event Log'!$I:$I,"Yes"))` |
| `H` | `SC Agst` | `=IF($A2="","",COUNTIFS('Event Log'!$A:$A,$A2,'Event Log'!$B:$B,$B2,'Event Log'!$E:$E,"Opponent",'Event Log'!$I:$I,"Yes"))` |
| `I` | `PPG` | `=IF($A2="","",COUNTIFS('Event Log'!$A:$A,$A2,'Event Log'!$B:$B,$B2,'Event Log'!$E:$E,"Us",'Event Log'!$H:$H,"Goal",'Event Log'!$O:$O,"PP")+COUNTIFS('Event Log'!$A:$A,$A2,'Event Log'!$B:$B,$B2,'Event Log'!$E:$E,"Us",'Event Log'!$G:$G,"Goal",'Event Log'!$O:$O,"PP"))` |
| `J` | `PPGA` | `=IF($A2="","",COUNTIFS('Event Log'!$A:$A,$A2,'Event Log'!$B:$B,$B2,'Event Log'!$E:$E,"Opponent",'Event Log'!$H:$H,"Goal",'Event Log'!$O:$O,"PP")+COUNTIFS('Event Log'!$A:$A,$A2,'Event Log'!$B:$B,$B2,'Event Log'!$E:$E,"Opponent",'Event Log'!$G:$G,"Goal",'Event Log'!$O:$O,"PP"))` |
| `K` | `PIM Us` | `=IF($A2="","",2*COUNTIFS('Event Log'!$A:$A,$A2,'Event Log'!$B:$B,$B2,'Event Log'!$E:$E,"Us",'Event Log'!$G:$G,"Penalty",'Event Log'!$H:$H,"2 min")+4*COUNTIFS('Event Log'!$A:$A,$A2,'Event Log'!$B:$B,$B2,'Event Log'!$E:$E,"Us",'Event Log'!$G:$G,"Penalty",'Event Log'!$H:$H,"4 min")+5*COUNTIFS('Event Log'!$A:$A,$A2,'Event Log'!$B:$B,$B2,'Event Log'!$E:$E,"Us",'Event Log'!$G:$G,"Penalty",'Event Log'!$H:$H,"5 min")+10*COUNTIFS('Event Log'!$A:$A,$A2,'Event Log'!$B:$B,$B2,'Event Log'!$E:$E,"Us",'Event Log'!$G:$G,"Penalty",'Event Log'!$H:$H,"10 min"))` |
| `L` | `PIM Opp` | `=IF($A2="","",2*COUNTIFS('Event Log'!$A:$A,$A2,'Event Log'!$B:$B,$B2,'Event Log'!$E:$E,"Opponent",'Event Log'!$G:$G,"Penalty",'Event Log'!$H:$H,"2 min")+4*COUNTIFS('Event Log'!$A:$A,$A2,'Event Log'!$B:$B,$B2,'Event Log'!$E:$E,"Opponent",'Event Log'!$G:$G,"Penalty",'Event Log'!$H:$H,"4 min")+5*COUNTIFS('Event Log'!$A:$A,$A2,'Event Log'!$B:$B,$B2,'Event Log'!$E:$E,"Opponent",'Event Log'!$G:$G,"Penalty",'Event Log'!$H:$H,"5 min")+10*COUNTIFS('Event Log'!$A:$A,$A2,'Event Log'!$B:$B,$B2,'Event Log'!$E:$E,"Opponent",'Event Log'!$G:$G,"Penalty",'Event Log'!$H:$H,"10 min"))` |

---

## Sharing Film Clips with Players & Parents

- **Use Filter Views** (**Data → Filter views → Create new filter view**) so coaches, players, or parents can filter `Event Log` by a single player (Column `F`) or event type (e.g., `Scoring Chance = Yes`) without affecting other viewers.
- Clicking any link in **Column `N` (`YouTube Link`)** jumps straight to that exact moment in the Unlisted YouTube game video.
- **2D Shot Map in Sheets (Optional):** Plot Columns `K` (`X%`) and `L` (`Y%`) in a **Scatter Chart** (`X` range `0–100`, `Y` range `0–100` with **Reverse axis order** enabled so the net is at the top, matching `Editor.html` and `Viewer.html`).

---

## Tips & Common Pitfalls

- **Goals and `+/-`:** Log goals via **🎯 Shot (`S`) → Goal (`1`)** so the shot location, player `G`/`SOG` stats, and team `+/-` are recorded together in one row. Use **🚨 Goal +/- (`G`)** only when you don't want to plot a shot location (those rows update `+/-` and team GF/GA, not individual `G`/`SOG`).
- **Power-Play / Shorthanded Goals:** Leave all on-ice skaters unselected when saving a special-teams goal so skaters aren't given an even-strength `+1`/`-1`.
- **Adjusted Timestamps:** If you paused a second late, use the **`-1s` / `+1s`** buttons inside the top-right popup to dial in the exact timestamp before saving.
