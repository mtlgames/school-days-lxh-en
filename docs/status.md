# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract: not started. Phases 0 (setup), 1 (recon, `docs/re/`), 2 (debug tool, `docs/re/debug.md`) and 3 (identity build) passed.
- **Done:** template, hooks, `rom.sha1`, pinned emulators and tools; disc, script VM, font and graphics survey; debug tool: warps to 58 scenes, save editor, string viewer, script finder; `tools/build.py --identity`: all archives written again from their entries, scripts and system pictures through the LZSS packer (`tools/lzss.py`, byte-exact), SHA-1 equals the dump.
- **Next:** phase 4, dump the text of `SN`/`SN2` (opcodes in `docs/re/script.md`) and the ELF ranges (`docs/re/elf.md`) to `script/`, with a script assembler that relocates labels and jumps, a roundtrip test and a coverage test. `build.build(out, edits)` takes `{"SN.AFS": {entry index: packed bytes}, "SLPM_670.15": bytes}`; the plain English build command comes with it.
- **For phase 5:** save slots store the script position as a byte offset, so saves from the Japanese game or an older build resume at the wrong place once text lengths change: store something stable or warn in the README (`debug.md` §Save data). Subtitle colour is chosen by comparing the speaker name with three ELF strings; translate both together. A script may unpack to 0x8080 bytes at most.
- **For phase 7:** `BG.AFS`/`BG2.AFS` can't move (`disc.md` §Directories): redrawn pictures must not make them bigger than now.
- **Open recon gaps:** line and length limits not measured on screen (marker build, phase 5). Earlier patches: none found.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
