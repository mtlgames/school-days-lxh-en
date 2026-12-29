# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release is next. Phase 8 passed (`python -X utf8 tools/phase8.py`); phase 9 has not started.
- **Done:** template, hooks, `rom.sha1`, pinned emulators and tools; recon; debug tool; identity build; all text in `script/` (25,824 entries, 21,690 to translate) with the way back into scripts and ELF; proportional font, wrapping backlog, save compatibility, marker build, width gate (phase 5); translation and English artwork (phase 6); insertion and build verification (phase 7); full emulator QA, movie playback verification, visual QA, centring, stress saves, and text coverage (phase 8).
- **Phase 8 (2026-12-29):** final build `build/schooldays_en.iso` (SHA-1 `823f283e204cc2d95c85e14f6c32061c0e03cfcb`, 716 stills + 15 movies, `phase7.py` + `check.py` + `phase8.py` all exit 0).
  - **Movies in PCSX2:** fixed CRI Sofdec `SFD ERROR(FF000F1C): Read buffer is small` by spreading GOP zero-stuffing evenly across pictures and preserving `vbv_buffer_size` (`tools/movie.py`); all lettered movies (`sdop.sfd`, `staffroll_01`, and all ending rolls) play cold-boot end-to-end with zero Sofdec errors and zero freezes.
  - **Graphics & visual QA:** resolved all `docs/re/graphics.md` open checks (`Hyottoko`, `Nishi-Harami`, `Takahiro Mizushima`, station & staff readings, added `4_03sb_G03_012.0`/`014.0` kitchen notes, fixed `4_03sb_L_003`, redrawn uniform chalk tallies on `4_03kas_C_003`, refined `6_05sd_E_001`, added Sekai phone `Mail`/`Menu` softkeys in `gfx/opening.tsv`, baseline-aligned paired credit columns in `tools/gfx_credits.py`). Full 70-sheet EN|JP tour reviewed by `antigravity:gemini-4-neon-high` via `vqa.py`: 70/70 `ok`, 0 issues, 0 stale, 0 polish lines unticked.
  - **Saves, centring & coverage:** stress saves (`work/saves/stress_en_full.ps2`, `stress_en_locked.ps2`, `all_titles.ps2`, `all_titles_2.ps2`) and bidirectional `save_cross.py --iso build/schooldays_en.iso` pass; `tools/check_inkbox.py` passes 8/8 boxes; `textcover.py` passes (`25807/25824 strings shown, 17 waived, 0 failing` via `docs/text_unshown.tsv`).
- **Next (phase 9):** package release (`python -X utf8 tools/release.py --version X.Y`), capture the 4 project-page screenshots into `docs/screenshots/`, verify the xdelta3 patch round-trip and release zip. Never run `gh release create` or change repo visibility without the user.
- **Local, keep:** `work/tl/`, `work/review/`, `work/qa/story/`, `work/qa/tour/`, `work/qa/tour_jp/`, `work/qa/cover/`, `work/qa/verdicts/`, `work/qa/manifest.tsv`, `work/saves/`, `work/gfx/` (gates need them). `work/cache/` (movie and texture cache) can be deleted; a full rebuild of it takes about an hour.
- **Emulator load:** smoke exits 124 when other repos keep the machine busy (log says "starved"); rerun, don't change the ROM.
- **Limits** (`tools/width_gate.py`; `px BOX TEXT`): subtitles 592 px a line, 2 lines a page; one option 592 px, one of two 284 px; chapter title 450 px and 63 bytes; ending 504 px and 63 bytes; dialog line 560 px; backlog text 253 bytes. A dialog line that code refers to has only its `room`. A script may unpack to 0x8080 bytes.
- **Open recon gaps:** none. Earlier patches: none found.
- **Open bugs:** none reproduced.
- **Waiting on the user:** nothing.
