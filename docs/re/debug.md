# Debug tool and game states

Everything here is verified in the emulator with `tools/debug/warp.lua` unless marked. `gp` is always `0x2560f0`;
"gp-X" below is the word at that address minus X.

## Use
- Check: `python -X utf8 tools/debug/regen.py [ISO]` (all scenes, edited saves, viewer sample; states in `work/states/`).
- One scene: `python -X utf8 tools/skill.py emu.py ISO --out work/qa/x --script tools/debug/warp.lua --var "SCENE='s1_143'"
  --frames 1500 --shot-every 100 --sheet`. Scene names and options: header of `warp.lua`; list: `scenes.tsv`.
- Find a script or line: `tools/debug/scripts.py find|text|op|movie`. It prints scene names.
- String viewer: `python -X utf8 tools/debug/viewer.py s1_143 | s1_143_2f0 | msg | all`: subtitles, choices, backlog-only
  lines and dialog strings in the game's own boxes. `--noshot` for coverage only (a shot is 200 KB). `all` on the
  original disc: 26,376 strings, every one shown (2026-12-29).
- Save editor: `tools/debug/save.py`; card files: `tools/debug/mc.py`.
- `emu.py --out DIR` goes on with a `memcard1.ps2` left in DIR, so menus differ on a second run: delete it first
  (`regen.py` does).

## Main loop (`001641a8`)
Mode word gp-0x77b4, its state gp-0x7798, previous mode gp-0x77ac:

| Mode | Handler | Screen |
|---|---|---|
| 0 | `00128fd8` | boot: card check (state 10), logos (0x15 and up) |
| 1 | `00131650` | title. gp-0x7634: 0 press start, 0xb menu, 200 LOAD, 0xd2 REPLAY |
| 2, 3 | `00163d68` | opening movie (attract) |
| 5 | `0015bb40` | ending list |
| 8 | `00161460` | music |
| 9 | `00136338` | game |
| 6, 7 | `0015c308`, `0015cf58` | leftovers of another game, see below |

ENDLIST and MUSIC work once any ending is seen: bits at gp-0x7470 (`0x24ec80`), 26 endings.

## Script VM
Step `0014c120`: PC gp-0x73b4, file in memory gp-0x74b4 (`0x635c00`, script 0 at `0x63dc80`: **a script may unpack to
0x8080 bytes at most**, the largest is 19,231), script number gp-0x7584 (archive index - 1), sub-state gp-0x7424
(0 = VM runs). Variables: operand `80nn`, nn >= 0x80: s16 at `0x1d03a10 + 2*nn`; below: flag bit at `0x1d06c20`.
- Op `02 num label` loads a script and runs it from label `label`; `04`/`57` call and return.
- Op `76` opens layer 2's archives and starts its script 0. No operands (`SN/chap4.zpk` is the only user).
- gp-0x728c = 1: an ending replayed from the list. It runs layer 2, has no SAVE, and op `6a` does nothing.
- The timeline clock gp-0x7464 counts 1/60 s; time codes are min:sec:frame at 24 frames. Op `7b` sets it, `7c` waits
  for it, `7d` points gp-0x73c4 at a subtitle block, which `00142070` reads entry by entry as the clock passes.

Sub-states seen: 1 pause menu, 5-8 timed choice, 0x14 backlog, 0x1e save prompt between chapters (op 77), 0x64 save,
0x65 replay save after an ending (op 6a), 0x6e load, 0x96 back to the title?, 0x97 the system save that follows it (guess), 0x38 leaving.

## Text drawing (for phase 5)
- Subtitles: `00142070`, 24 px per two-byte character, centred with `320 - 6 * bytes`; one line at y 0x176, two at
  0x15e and 0x176. A colour depends on the speaker string, compared with three names at `0x24e538`, `0x24e540`,
  `0x24e548`, so those three change together with the script's (`elf.md`). It never shows: four speakers' lines are
  all grey levels in the original too.
- Backlog: `00136ac0` copies the speaker (with brackets) and the "whole" strings into 1,024 slots of 256 bytes, 48
  bytes a line. Type 5 entries show only there.
- Dialog box: `0012a378(pos, colour, prio, line1, line2, line3, yes/no)` and `0012a760` (four lines); lines centred.
- Chapter titles (op 55) are copied to `0x1d06950` (64 bytes) and show in the save list.
- The drawing functions and what the English build changes in them: `font.md`.
- SELECT turns subtitles off, START toggles the auto/skip display (guess), L1 rewinds, R1 skips to the next scene.

## Save data (`BISLPM-67015/BISLPM-67015`, 64,536 bytes)
| Offset | Content |
|---|---|
| 0 | system block, 0x84 bytes; 0x80: endings seen |
| 0x84 | 230 slots of 0x118 bytes, 8 to a page of the SAVE/LOAD list: slot 0 is page 001 row 1, slot 72 page 010 row 1. Which of the later ones REPLAY saves and quick saves use is not known |
| 0xfc14 | checksum `~(word0 * 0x3f06)`: a bug in the game's loop, only the first word counts |

Slot: +0 used, +4 date (BCD: s, m, h, -, d, m, y), **+0xc script position as a byte offset** (from `0x63dc80`), +0x10
layer, +0x14 flags, +0x24 variables, +0x44 script number, +0xd0 chapter title (64 bytes; `0014b850` writes it, `0012ac38` draws
it from its first byte, no scrolling). The offset is the last save point (`script.md` "Save map"), minus 0x8080 for every
script but number 0. The English build converts it to the original script's when saving and back when loading.

## Leftovers that never show (verified: no reference, or no code path stores their state)
- No caller at all: `0014ee78` (`sndmenu.spc`), `00153c20` (`help.spc`), `0015b080` (`cl.spc`).
- State never set: `00152a30` (`stymenu.spc`, sub-state 0x82); `001540e8` (`name.spc`, 0x8c: only op `39 7`, in no
  script); `00155df0` (`chart.spc`, 0x87) and quick load (0x78): only from the menu of ops 31/32, in no script.
- Modes 6 (`shortcut.spc`) and 7 (`album.spc`): the title enters them only from submenus it opens when coming back from
  them. Mode 7 hangs when forced.
- Dialogs of sub-states 0x136, 0x140 and 300 (load, quick load, episode jump): never stored.
- 155 of the 1,758 scripts can't be reached by any `02`/`04`/`76` from script 0 of either layer, among them
  `opening6.zpk`, the only user of `koujimv.sfd`: `scripts.py dead`.
