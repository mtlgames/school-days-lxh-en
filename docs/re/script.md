# Script bytecode (SN.AFS, SN2.AFS)

Verified = `python -X utf8 tools/scn.py check work/disc/SN work/disc/SN2`: all 1,758 files parse to their last
byte (298,813 instructions) and every jump target lands on an instruction boundary (`tools/disc.py x work/disc SN SN2`
first). VM: dispatcher `0014c120`, handler table `0x206ec8` (one pointer per opcode byte).

## File
u32 offsets (label table, jumped through by op 02/82), first = entry point; then instructions. Jump operands are
absolute file offsets, so **changing a string's length means relocating every label and `j` operand** (verified
operand kinds; `0.zpk` also keeps data and stubs between its table and entry point, `3a` points into it).

## Operands
`w` 2 bytes (high byte 0x80 = variable reference), `j` u32 offset, `s` NUL-terminated Shift-JIS, `b` 1 byte.
Signatures per opcode: the tables in `tools/scn.py`. Opcodes >= 0x80 mostly alias `op & 0x7f`.

## Text carriers (verified by parsing; how each is drawn: `debug.md` §Text drawing)
| Opcode | Content |
|---|---|
| `7d` `}` | subtitle block: entries until a 00 byte. Type 1: start, end, speaker, part, whole. 2: start, end, part. 3: start, end, speaker, part1, part2, whole. 4: start, end, part1, part2. 5: time, speaker, text. Speaker empty = narration. |
| `54` | timed choice: w, w, count, time, then count x (w, text). 417 strings. |
| `31`/`32` | menu choice: count x (w, w, jump, text). None with Japanese text found yet. |
| `55` | chapter title, e.g. `2話｢二人の距離｣` (134). |
| `7b` `{`, `7c` `\|` | time codes, not text. |

Entry types (1/2/3/4/5 = 20215/820/2394/348/2309). Types 1 and 3 are a page of one or two lines, 2 and 4 the next page
of the same line, timed by the voice; "whole" is the backlog's text (`debug.md`). It is the pages joined, often with a
「、」 or a space added; in 163 lines it says more (sighs, laughs), in two it is empty (their backlog line is blank).
A type 5 can be followed by pages too (two scripts). The type follows the number of lines, so English may use one line
or two whatever the Japanese has.

## script/ and the way back (`tools/script_text.py`, format in its header)
1,619 JSON files, 25,824 entries, 21,690 to translate: the others stand beside the same line as an earlier one and point
to it (`same`). `check` writes all 1,758 scripts and the ELF again from the entries: byte-identical (verified).
`scn.assemble` relocates: a label or jump operand that is the start of an instruction moves with it, every other value
stays (`0.zpk`'s stub table; 77 `01`/`03` jumps to 0 in the padding after the last `05`, never reached: guess).
Verified on one script with every string changed in length: all targets land on the same instructions. Not yet run in the
emulator with other lengths. Coverage (`tests/test_script.py`): no kana outside the string operands.
The four options of `0.zpk`'s choice are a debug menu behind an unconditional `02`: never shown.

Size: about 269k characters to translate, 66 speaker names.
`SN` holds the common route and chapter 2, `SN2` the rest; only `0.zpk`, `chap4.zpk`, `mesnum.spc` share names
(contents differ).

## Message codes
`%N`, `%C`, `%X`... handled by `0012a0b0` (strips codes, cuts at 64 bytes), which nothing calls: leftover. No `%` codes
in the script strings.
