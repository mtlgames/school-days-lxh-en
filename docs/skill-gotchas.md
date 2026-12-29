# Skill gotchas

One line each: the reference file it belongs in, then the fact. The PS2 siblings' lists
(`../tenshou-gakuen-gekkouroku-en/docs/skill-gotchas.md` and `../tenshou-gakuen-gensouroku-en/`) apply here too.

- `references/setup.md`: the GUI keyboard check needs no game: start `pcsx2-qt.exe -bios`, press L (circle) on "Select language" with `orca computer press-key --app pid:N --key l`; the window needn't come forward.
- `references/platform-ps2.md`: dual-layer DVD: `iso9660.py` sees layer 0 only. The second volume starts 16 sectors before its `CD001`, with LBAs and UDF of its own; each volume's zeroed tail takes files that grow (`tools/build.py` here).
- `references/platform-ps2.md`: AFS name tables from the common packer end each 48-byte entry with the i-th word of the header, not the entry's size.
- `references/pipeline.md` §Extract: splitting ELF data at NULs glued a double (`..b9 3f`) to the song title after it; checking that no reference lands inside an extracted string found it (`tests/test_script.py` here).
- `references/platform-ps2.md`: Ghidra's MIPS decompiler cuts functions short at the R5900's three-operand `mult` and `mfhi1`: find callers with `disasm.py xref --arch mips64`, not in the decompiled text.
- `references/platform-ps2.md`: armips 0.11 for the EE: no `li.s` (use `lui` + `mtc1`), and an `equ` with the name of an `.incbin` `-strequ` clashes silently.
- `references/pipeline.md` §Width gate: a "not seen yet" list may build its question marks from the name's byte count (one two-byte "？" per two bytes), so longer English names overflow a line nobody translated: shoot lists locked as well as unlocked.
- `references/pipeline.md` §Marker: saves that hold a script offset break when text changes length; a small original-to-new table in each changed script and two hooks (save, load) keep old saves working (`tools/scn.py with_savemap`, `src/text.asm MapPosition` here). First list which ops set the save point: nearly all may stand before any text.
- `references/pipeline.md` §Identity: greedy LZSS missing the original bytes: try Okumura's `lzss.c` tree search as is (`tools/lzss.py` here); its choice among equal matches is what differs.
- `references/translation.md` §Review: one glossary name can also be an ordinary noun (乙女 means a young lady in Sekai's joke). Check both the setup and the retort. Speaker labels in the original can be wrong even when the extraction round-trips.
- `references/graphics.md` §Survey: in PS2 AFS archives the same filename can hold several staff rolls with different theme credits. Sample by archive index before drawing.
- `references/platform-ps2.md` §Video: the opening SFD reports 47.95 tbr but displays about 23.98 pictures per second. Use decoded presentation times for the lettering.
- `references/platform-ps2.md` §Video: burn lettering into Sofdec by rewriting only the video packet payloads, GOP by GOP, never bigger than before (`tools/movie.py` here). The originals' quantiser matrices can be too fine to get smaller even at q=31 (use the defaults), and each packet's PTS/DTS must be rewritten for the picture that now starts in it.
- `references/platform-ps2.md` §Video: to drop a PES stamp, the 0xFF stuffing goes before the STD buffer field, never after it (the demuxer reads it as video). A lettering gate must decode every built movie and count frames (`tools/stamps.py`): byte-range and timestamp checks pass on a corrupt stream.
- `references/platform-ps2.md` §Video: CRI Sofdec scans from each picture start code (`00 00 01 00`) to the next start code into its `max_bps` read buffer and rejects a single large zero-fill at the end of a GOP with `SFD ERROR(FF000F1C): Read buffer is small` (and drops playback if `vbv_buffer_size` changes). Spread zero stuffing evenly across every picture in the GOP and keep the original sequence header's `vbv_buffer_size` (`tools/movie.py` `spread_zeros`).
- `references/graphics.md` §Edit and re-import: a redraw made from an exported PNG can have lost the texture's alpha; compare with the decoded texture, or letters with a black outline leave the Japanese outline behind.
