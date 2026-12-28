# Skill gotchas

One line each: the reference file it belongs in, then the fact. The PS2 siblings' lists
(`../tenshou-gakuen-gekkouroku-en/docs/skill-gotchas.md` and `../tenshou-gakuen-gensouroku-en/`) apply here too.

- `references/setup.md`: the GUI keyboard check needs no game: start `pcsx2-qt.exe -bios`, press L (circle) on "Select language" with `orca computer press-key --app pid:N --key l`; the window needn't come forward.
- `references/platform-ps2.md`: dual-layer DVD: `iso9660.py` sees layer 0 only. The second volume starts 16 sectors before its `CD001`, with LBAs and UDF of its own; each volume's zeroed tail takes files that grow (`tools/build.py` here).
- `references/platform-ps2.md`: AFS name tables from the common packer end each 48-byte entry with the i-th word of the header, not the entry's size.
- `references/pipeline.md` §Extract: splitting ELF data at NULs glued a double (`..b9 3f`) to the song title after it; checking that no reference lands inside an extracted string found it (`tests/test_script.py` here).
- `references/pipeline.md` §Identity: greedy LZSS missing the original bytes: try Okumura's `lzss.c` tree search as is (`tools/lzss.py` here); its choice among equal matches is what differs.
