# SLPM_670.15

MIPS R5900 ELF: code `0x100000-0x2003b8` (file 0x1000), data `0x200400-0x24e83e` (file 0x101400), bss after.
Ghidra: `tools/ghidra/DumpC.java` (all functions) and `DumpVM.java` (opcode handlers), headless,
`-processor MIPS:LE:64:64-32addr`; outputs go to `work/ghidra/`. `rea` cannot open it on Windows.

## Text in the ELF
The ranges are in `tools/elf.py`: `TEXT` (what the game can show, in `script/elf.json`) and `UNUSED` (Japanese from
another game on this engine or from screens that never open, each with its reason). `python -X utf8 tools/elf.py` lists
every string with what refers to it. Verified: every string of `TEXT` has a reference, none is entered in the middle, and
`tests/test_script.py` finds no Japanese outside the two lists. Live or leftover was decided by the function that refers
to a string and the dead screens of `debug.md`.

| `TEXT` box | Referred to by |
|---|---|
| msg | pointer tables `2069d8`-`206a48` (memory card), `206b00` (TV output) and code (`0012bb14`, `0012e59c`, `0012f9fc`, `00143d14`) |
| ending | table `208528`, 36 names (`0015bb44`), some of them "from" a song |
| song | table `208800`, 28 titles (`00161464`). ASCII titles are in it, so that list can draw one-byte text |
| speaker | `24e538` + 8n, compared with the script's speaker names (`00142074`); 8 bytes each, and "Kotonoha" needs 9 |
| ui | yes / no / slash, brackets round a backlog speaker, ending percentage |
| icon | the save's name in the console's browser |

`apply_elf` writes in place what fits `room`. Longer English moves to `elf.FREE` (the unused name-entry character sets,
7.7 KB) if only pointer words refer to it; a string that code points to (`lui`/`addiu`, `elf.references`) can't move and
the build stops. The three speaker names share their 24 bytes: "Makoto", "Sekai" and "Kotonoha" need 22, and the
`addiu`s of `00142070` (`elf.SPEAKER_REFS`) follow them.

## Disc
Files are found by name (`\sn.afs`, `\sn2.afs`, ...): no LBA literals. AFS entries are 2048-aligned, in order.
Both volumes have about 10,200 zeroed sectors (20 MB) free after their last file (the last sector of the image is
a UDF anchor), so a grown archive can move there. AFS entries appear to be opened by index (`00128680(partition,
index)`): keep entry order.
