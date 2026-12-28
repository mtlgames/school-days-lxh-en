# Script bytecode (SN.AFS, SN2.AFS)

Verified = `python -X utf8 tools/scn.py check work/disc/SN work/disc/SN2`: all 1,758 files parse to their last
byte (298,814 instructions) and every jump target lands on an instruction boundary (`tools/disc.py x work/disc SN SN2`
first). VM: dispatcher `0014c120`, handler table `0x206ec8` (one pointer per opcode byte).

## File
u32 offsets (label table, jumped through by op 02/82), first = entry point; then instructions. Jump operands are
absolute file offsets, so **changing a string's length means relocating every label and `j` operand** (verified
operand kinds; `0.zpk` also keeps data and stubs between its table and entry point, `3a` points into it).

## Operands
`w` 2 bytes (high byte 0x80 = variable reference), `j` u32 offset, `s` NUL-terminated Shift-JIS, `b` 1 byte.
Signatures per opcode: the tables in `tools/scn.py`. Opcodes >= 0x80 mostly alias `op & 0x7f`.

## Text carriers (verified by parsing; screen behaviour is a guess until the marker build)
| Opcode | Content |
|---|---|
| `7d` `}` | subtitle block: entries until a 00 byte. Type 1: start, end, speaker, part, whole. 2: start, end, part. 3: start, end, speaker, part1, part2, whole. 4: start, end, part1, part2. 5: time, speaker, text. Speaker empty = narration. |
| `54` | timed choice: w, w, count, time, then count x (w, text). 417 strings. |
| `31`/`32` | menu choice: count x (w, w, jump, text). None with Japanese text found yet. |
| `55` | chapter title, e.g. `2話｢二人の距離｣` (134). |
| `7b` `{`, `7c` `\|` | time codes, not text. |

Entry types (1/2/3/4/5 = 20215/820/2394/348/2309). "part" strings are the line shown so far; "whole" is the full
line (guess: the backlog's). The part must stay a prefix of the whole in English.

Size: about 650k characters in the strings including the repeats, 21,012 unique strings, 67 speaker names.
`SN` holds the common route and chapter 2, `SN2` the rest; only `0.zpk`, `chap4.zpk`, `mesnum.spc` share names
(contents differ).

## Message codes
`%N`, `%C`, `%X`... handled by `0012a0b0` (strips codes, cuts at 64 bytes): used for names in ELF text. No `%`
codes found in the script strings.
