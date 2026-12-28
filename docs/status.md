# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build: not started. Phases 0 (setup), 1 (recon, `docs/re/`) and 2 (debug tool, `docs/re/debug.md`) passed. No build yet.
- **Done:** template, hooks, `rom.sha1`, pinned emulators and tools; disc, script VM, font and graphics survey; debug tool: warps to 58 scenes (menus, saves, choices, chapters, movies, endings), save editor, string viewer, script finder.
- **Next:** phase 3, `tools/build.py`: unpack and repack the untouched disc (two layers, AFS, LZSS: `docs/re/disc.md`), then warp the rebuilt ISO with `tools/debug/regen.py ISO`.
- **For phase 5:** save slots store the script position as a byte offset, so saves from the Japanese game or an older build resume at the wrong place once text lengths change: store something stable or warn in the README (`debug.md` §Save data). Subtitle colour is chosen by comparing the speaker name with three ELF strings; translate both together. A script may unpack to 0x8080 bytes at most.
- **Open recon gaps:** line and length limits not measured on screen (marker build, phase 5). Earlier patches: none found.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
