# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build: not started. Phases 0 (setup), 1 (recon, `docs/re/`), 2 (debug tool, `docs/re/debug.md`), 3 (identity build) and 4 (extract, `docs/re/script.md`, `docs/re/elf.md`) passed.
- **Done:** template, hooks, `rom.sha1`, pinned emulators and tools; disc, script VM, font and graphics survey; debug tool: warps to 58 scenes, save editor, string viewer, script finder; `tools/build.py --identity`: all archives written again from their entries, scripts and system pictures through the LZSS packer (`tools/lzss.py`, byte-exact), SHA-1 equals the dump; all text in `script/` (25,824 entries, 21,690 to translate, about 269,000 characters) with the way back into scripts and ELF, roundtrip and coverage tests; `tools/build.py` builds with the English of `script/` (none yet: equals the dump).
- **Next:** phase 5. First a few English lines of other lengths in the emulator: relocated scripts are tested on their structure only, not run yet. Then how the game draws one-byte text (the song list has ASCII titles) and the font decision, then the marker build (fill `en` in memory, as `tests/test_script.py` does, never in `script/`) and the width gate; entry ids are the debug viewer's.
- **For phase 5, ELF:** strings are written in place and must fit `room`; "Kotonoha" is one byte too long for the speaker comparison at `24e548` (`docs/re/elf.md`). Moving strings and the free space for them are still to do.
- **For phase 6:** `tools/batches.py` is not copied yet. Its adapter must skip entries with `same`, treat `[n]` as free and `[next]` as fixed, and take `whole` as information only.
- **For phase 5, scripts:** save slots store the script position as a byte offset, so saves from the Japanese game or an older build resume at the wrong place once text lengths change: store something stable or warn in the README (`debug.md` §Save data). Subtitle colour is chosen by comparing the speaker name with three ELF strings; translate both together. A script may unpack to 0x8080 bytes at most.
- **For phase 7:** `BG.AFS`/`BG2.AFS` can't move (`disc.md` §Directories): redrawn pictures must not make them bigger than now.
- **Open recon gaps:** line and length limits not measured on screen (marker build, phase 5). Earlier patches: none found.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
