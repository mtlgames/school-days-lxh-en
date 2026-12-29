# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator is next. Phase 7 passed (`python -X utf8 tools/phase7.py`); phase 8 has not started.
- **Done:** template, hooks, `rom.sha1`, pinned emulators and tools; recon; debug tool; identity build; all text in `script/` (25,824 entries, 21,690 to translate) with the way back into scripts and ELF; proportional font, wrapping backlog, save compatibility, marker build, width gate (phase 5); translation and English artwork (phase 6).
- **Phase 7:** `tools/build.py` puts text, 713 stills plus the SYS and SV pictures (`tools/gfx_insert.py`) and 15 lettered movies (`tools/movie.py`) into `build/schooldays_en.iso` (SHA-1 `bf4a879350a37e1d9232781af2ddc27fea7e26e5`, 2026-12-29). All `docs/polish.md` notes resolved; story gate 18/18 current. Methods: `docs/re/graphics.md` "Insertion".
- **Phase 7 review fixes (2026-12-29):** episode-number cards no longer keep the kanji outlines; `gfx/opening.tsv` is frame-exact with moving cards; movie packet times never run backwards; `check.py` runs lint and width gate; `writes.py` checks ELF, font and picture ranges; phase 7 also runs `jp_check.py` and `stamps.py` (every built movie decodes with all its frames). Both Minor findings fixed too. Round 2 (2026-12-29) fixed: Japanese peeking at four card exits and two bubble edges in `gfx/opening.tsv`; `jp_check.py` now scans every built script without `--orig`. Not re-reviewed yet.
- **Next (phase 8), movies first:** no movie has been played in PCSX2 yet, only decoded with ffmpeg. Play the opening, `staffroll_01` and an ending credits movie from a cold boot: picture, sync with audio, no stutter or freeze at re-encoded groups. If Sofdec rejects them, look at the added sequence headers and packet times in `tools/movie.py`. Then routes and contact sheets, every redraw in-game (checks listed in `docs/re/graphics.md`: inferred details, station readings, staff name readings), `textcover.py`, stress saves. Set the phase 8 check (the placeholder uses `$SKILL`; write it as `python -X utf8 tools/skill.py qa_gate.py check ...`).
- **Local, keep:** `work/tl/`, `work/review/`, `work/qa/story/`, `work/gfx/` (gates need them). `work/cache/` (movie and texture cache) can be deleted; a full rebuild of it takes about an hour.
- **Emulator load:** smoke exits 124 when other repos keep the machine busy (log says "starved"); rerun, don't change the ROM.
- **Limits** (`tools/width_gate.py`; `px BOX TEXT`): subtitles 592 px a line, 2 lines a page; one option 592 px, one of two 284 px; chapter title 450 px and 63 bytes; ending 504 px and 63 bytes; dialog line 560 px; backlog text 253 bytes. A dialog line that code refers to has only its `room`. A script may unpack to 0x8080 bytes.
- **Open recon gaps:** none. Earlier patches: none found.
- **Open bugs:** none reproduced.
- **Waiting on the user:** nothing.
