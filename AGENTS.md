# School Days L×H (PS2, SLPM-67015) English translation

Skill: translate-retro-game; `python tools/skill.py` prints its folder. Read its SKILL.md and `references/platform-ps2.md` before ROM, text or QA work. `python -X utf8 tools/skill.py <script> ARGS` runs one of its scripts from any shell; never paste a `plugins/cache/<hash>` path.

## Commands (run from repo root)
- Build:    `python -X utf8 tools/build.py`  -> build/schooldays_en.iso (the dump with the English of `script/` and `gfx/`; `--identity`: no edits, must equal the dump; insert gate: `tools/phase7.py`)
- Check:    `python -X utf8 tools/check.py`  (every test in `tests/`; the pre-commit hook runs this; fresh clone: `git config core.hooksPath tools/hooks`)
- Smoke:    `python -X utf8 tools/smoke.py build/schooldays_en.iso`  (no argument: the original disc)
- Debug:    `python -X utf8 tools/debug/regen.py [ISO]`  (every scene, edited saves, string viewer; warps, script finder, viewer, save editor: `docs/re/debug.md`). Never ask the user for a save or to play somewhere.
- Fit:      `python -X utf8 tools/width_gate.py`  (every English line against its box, `docs/boxes.tsv`; `px BOX TEXT` measures one)
- Marker:   `python -X utf8 tools/marker.py`  -> build/marker.iso, every string its id at full width; `tools/debug/boxes.py` shoots each box of it, `tools/debug/save_cross.py` tests old saves (both: `--iso` for another build)
- Release:  `python -X utf8 tools/release.py --version X.Y`  (from phase 9 on; never publish without the user)
- Clean:    `python -X utf8 tools/skill.py clean.py`  (published projects: lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original: `rom/School Days LxH (Japan).iso` (gitignored dual-layer DVD image, 6.8 GB; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`).
- Emulators, this repo's own copies (gitignored; refetch with `tools/skill.py fetch_emu.py <name> --version <tag>`): `tools/pcsx2-headless/` qa-2 (all automated runs), `tools/pcsx2/` v2.8.2 (playing, Qt debugger; make it portable: empty `portable.ini` beside the exe, `tools/emu-config/PCSX2.ini` into `inis/`), BIOS `tools/bios/ps2-0230j-20080220.bin` (`ps2-bios`).
- Tools, same way: `tools/mkps2iso/` v1.1.1, `tools/armips/` v0.11.0, `tools/xdelta3/` v3.1.0.
- Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/` (JSON; fields and `[n]`, `[next]`: header of `tools/script_text.py`, which dumps and checks it; ELF ranges: `tools/elf.py`). Encoding is plain Shift-JIS, no table. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: use the plugin's types (`translate-retro-game:translator`, `reviewer`, `visual-qa`, `playtester`, `graphics`), never general-purpose. Independent reviews: the review agent in `docs/decisions.md` D8.
- The user's decisions, with reasons: `docs/decisions.md`. Read it before asking anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Reproduce in the emulator, fix, commit with `Fixes #N`, update `docs/status.md`.
- `emu.py` runs queue for machine-wide slots shared with other repos: run them in the background, don't raise `EMU_SLOTS`, never pipe `emu.py` (redirect to a file).

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
