# SLPM_670.15

MIPS R5900 ELF: code `0x100000-0x2003b8` (file 0x1000), data `0x200400-0x24e83e` (file 0x101400), bss after.
Ghidra: `tools/ghidra/DumpC.java` (all functions) and `DumpVM.java` (opcode handlers), headless,
`-processor MIPS:LE:64:64-32addr`; outputs go to `work/ghidra/`. `rea` cannot open it on Windows.

## Text in the ELF (verified by decoding; which screens use each is a guess until the marker build)
| Range | Content |
|---|---|
| `23aef8-23af10` | two names from another game on this engine (leftover) |
| `23ba40-23c038` | memory card, save/load messages |
| `23c1f0-23c6d0` | TV output, progressive mode, episode jump prompts, name codes (`%N...`) |
| `23c9d0-23ea10` | name-entry kana and kanji tables (not to translate) |
| `23ee60-23fc68` | ending list: ending names and titles |
| `24e370-24e6d0` | yes/no, character names |

## Disc
Files are found by name (`\sn.afs`, `\sn2.afs`, ...): no LBA literals. AFS entries are 2048-aligned, in order.
Both volumes have about 10,200 zeroed sectors (20 MB) free after their last file (the last sector of the image is
a UDF anchor), so a grown archive can move there. AFS entries appear to be opened by index (`00128680(partition,
index)`): keep entry order.
