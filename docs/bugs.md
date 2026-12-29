# Bugs

Tick `- [x] (fixed in <build>)` once re-checked from the cited state.

## 2026-12-29 playtest - schooldays_en.iso sha1 823f283e204c
Evidence: `work/playtest/pt_ep4-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in e146ffb8c47d; re-checked cold boot `s1_556` in `work/qa/recheck_ep4_banner/f000720.png`) step 0007 - text - Episode 4 hallway background poster - Capital "S" of "Sakakino Festival" is clipped off at the top edge of the teal vertical wall banner (visible on f000270 and final frame; the wide-angle hallway shot in step 0008 shows the same poster unclipped) - "Sakakino Festival"

## 2026-12-29 playtest summary - all chapters and menus
Seven parallel agent playtesters ran on `build/schooldays_en.iso` (16–18 `play.py` steps each):
- `pt_ep1` (Title -> New Game -> Episode 1, notes, choice, backlog, pause/save): 0 issues.
- `pt_ep2` (Episode 2, choice, backlog, pause menu): 0 issues.
- `pt_ep3` (Episode 3, choice, backlog): 0 issues.
- `pt_ep4` (Episode 4 festival, two choices, backlog): 1 visual issue (clipped hallway banner above), fixed in `tools/gfx_festival.py` and verified in-game on `e146ffb8c47d`.
- `pt_ep5` (Episode 5 on Layer 2, choice, backlog): 0 issues.
- `pt_ep6` (Final Episode, choice, backlog): 0 issues.
- `pt_menus` (Title menu, LOAD pages, ENDLIST 100%, MUSIC playback, LOAD Slot 1 into gameplay): 0 issues.
