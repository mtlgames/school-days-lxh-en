# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate: not started. Phases 0 (setup), 1 (recon, `docs/re/`), 2 (debug tool, `docs/re/debug.md`), 3 (identity build), 4 (extract, `docs/re/script.md`, `docs/re/elf.md`) and 5 (engine and marker build, `docs/re/font.md`) passed.
- **Done:** template, hooks, `rom.sha1`, pinned emulators and tools; recon; debug tool; identity build; all text in `script/` (25,824 entries, 21,690 to translate, about 269,000 characters) with the way back into scripts and ELF. Phase 5: proportional letters and a backlog that wraps at spaces (`src/text.asm`, `tools/engine.py`, `tools/font.py`), longer ELF strings move to free space, saves work both ways with the Japanese game (`tools/debug/save_cross.py`); marker build (`tools/marker.py`), a measured shot per box (`docs/boxes.tsv`, `tools/debug/boxes.py`), width gate (`tools/width_gate.py`).
- **Next:** phase 6: `glossary.md` (names, terms, voices), `tools/batches.py` with its adapter, briefs, then batches. The adapter must skip entries with `same`, treat `[n]` as free and `[next]` as fixed, and take `whole` as information only.
- **Limits for phase 6** (run `tools/width_gate.py` on every batch; `px BOX TEXT` measures one text): subtitles 592 px a line (about 62 letters), 2 lines a page; one option 592 px, one of two 284 px, 2 lines each; chapter title 450 px and 63 bytes; ending 504 px and 63 bytes; song 504 px; dialog line 560 px. A backlog text has 253 bytes. "？" (`24e6d0`) must be a one-byte "?", the icon title stays as it is. A dialog line that code refers to can't move and has only its `room` (the build says so). A script may unpack to 0x8080 bytes.
- **For phase 7:** `BG.AFS`/`BG2.AFS` can't move (`disc.md` §Directories): redrawn pictures must not make them bigger than now.
- **Open recon gaps:** none. Earlier patches: none found.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
