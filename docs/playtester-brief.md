# Playtester brief - School Days L×H (PS2)

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- ROM (build under test: `build/schooldays_en.iso`), a session dir of your own, and a goal ("play through Episode 2"). Optional:
  `--sav` (a memory card; preferred for menus/loads) or `--state` to start at a chapter on this exact build.
- Turn budget (default 25 calls per chapter for this FMV visual novel). Stop at the goal or the budget, whichever comes first.
- Genre notes from this file's last section, and `glossary.md` for names.
- `docs/bugs.md` if it exists: known bugs. Don't report an open one again; do report a ticked one that is back.

## The loop
```
python -X utf8 tools/skill.py play.py SESSION --rom ROM --wait 1050                # cold boot, step 0000
python -X utf8 tools/skill.py play.py SESSION --rom ROM --state STATE --wait 60    # start from fresh state
python -X utf8 tools/skill.py play.py SESSION circle --wait 120                    # press circle, wait 120 frames
python -X utf8 tools/skill.py play.py SESSION --wait 300 --every 60                # watch FMV dialogue with contact sheet
python -X utf8 tools/skill.py play.py SESSION --back 2                             # undo 2 steps (wrong choice, stuck)
```
Each call prints one PNG path (and contact sheet paths when `--every` is used). Read the PNG(s), then decide the next press. Never read a PNG in the same batch of tool calls as the command that makes it.
- Always run commands from the repo root using `python -X utf8 tools/skill.py play.py ...`.
- One to four presses per call. Batch presses only on a screen you understand; on a new screen, press once and look.
- `--back` then a replay reuses the step numbers and overwrites that step's shot: note an issue before undoing.

## Watch for (each shot)
- Japanese left on screen (outside the standing non-bugs below); garbage or missing glyphs; text clipped by or spilling out of its box; a line cut mid-word, a page ending mid-sentence, an empty box where text belongs.
- English that reads wrong: typos, a name that differs from `glossary.md`, a menu label that doesn't say what the option does, a choice whose answer doesn't match the question.
- Freezes, black screens, a cursor that doesn't move, input that does nothing, Sofdec video corruption.

## Genre notes (School Days L×H PS2)
- **Interactive Anime Visual Novel:** Scenes play continuously as voiced FMV with timed English subtitles (they advance automatically without pressing buttons! Do NOT spam `circle` during normal dialogue — use `--wait 240 --every 60` or `--wait 360 --every 90` to watch scenes and read subtitles via contact sheets!).
- **PS2 Controls:**
  - `circle`: Confirm / Select (Japanese PS2 standard).
  - `cross`: Cancel / Back.
  - `start`: Press START on title screen; during gameplay toggles playback/skip indicator.
  - `select`: Toggles subtitles on/off (avoid unless testing).
  - `square`: Opens the in-game **Pause Menu** (SAVE / LOAD / TITLE).
  - `triangle`: Opens the **BACKLOG** (scrollable dialogue history with `[Speaker]` names). Press `up`/`down` to scroll, `cross` to close.
  - `r1`: Skips forward to the next scene/choice! Use `r1` to advance quickly across long voiced dialogue segments to reach choices, stills, and later scenes within your turn budget!
  - `l1`: Rewinds to the previous scene.
  - `left` / `right`: Move cursor on timed choices (two options side-by-side at bottom of screen) and in Pause/Yes-No dialogs.
  - `up` / `down`: Move cursor in Title Menu, Save/Load list, Endlist, Music menu, Backlog.
- **Timed Choices:** Choices appear at the bottom of the screen with a countdown timer (Wait or pick left/right + `circle`). Letting a choice time out is also a valid game mechanic in School Days!
- **Standing non-bugs (do NOT report these as bugs):**
  - The official `School Days L×H` logo keeps its small katakana `スクールデイズ` (decision D5).
  - Text baked into animated scene FMVs (background posters, sliding animation clips, train ads, gag pop-ins) is untouched original cutscene video per D12; all static BG/SYS/SV stills and the 15 lettered movies (opening + credits) are translated.
  - Original English UI graphics (`START`, `LOAD`, `REPLAY`, `ENDLIST`, `MUSIC`, `SAVE`, `YES`, `NO`, `SELECT`, `PAGE`) are kept as-is.
  - Subtitles have no speaker name on screen (speaker names appear in `[Name]` brackets in the BACKLOG, matching the original game).

## Report
### Route
What you reached, steps used, last step number (so the controller can resume from `SESSION/NNNN.p2s`).
### Issues
Most severe first, one checklist line each (the controller files them with `play.py --export`):
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it (`step 0038-0050` for a range). Severity: `blocker` (freeze, can't progress), `text` (Japanese, overflow, garbage, wrong name), `wording` (reads badly, misleading).
If you found zero issues, explicitly write `None.` under `### Issues`.
### Notes
Controls and screens verified, for the next playtester.
