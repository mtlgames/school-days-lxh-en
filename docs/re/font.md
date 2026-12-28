# Font and text drawing

## GAKU_M.FNT
Verified by rendering: 8192 glyphs, 24x24, 2bpp, stored two per 288-byte cell (glyph `g`: cell `g // 2`, low two bits
of each nibble when `g` is even, high two when odd). Glyph order is JIS X 0208: `g = (ku - 1) * 94 + (ten - 1)`.
Levels: 0 clear, 1 solid, 2 half, 3 faint. Loaded by name (`gaku_m.fnt`, ELF `0x23abf0`) to `0x1a19f00`.

One-byte characters have glyphs too, in rows the standard leaves empty: `byte + 0x2cf` below 0x80, `byte + 0x2ad` from
0x80 (half-width katakana 0xa1-0xdf). The game drew them 12 px wide (song list). Verified in the emulator.

## The game's drawers
| Function | Draws | Called by |
|---|---|---|
| `001057e8` | one outlined character; f12 f13 scale, a1 float x y | the two below |
| `00109a60`, `00109d18` | a line from its left end, 12 px a byte (the same code twice) | dialogs, save list, ending and song lists; subtitles, choices |
| `00107cd0` | one backlog character, a1 short x y | `00109de8`: the backlog, new line every 48 bytes |
| `00106dc8`, `00104eb8` | plain and pooled characters | only leftovers (`debug.md`) and ops 31/32, which no script uses |

Ghidra cuts functions short at the R5900's three-operand `mult` and `mfhi1`-style ops, so callers must come from
`disasm.py xref`, not from the decompiled text (the choice drawing in `00143d10` was hidden that way).

Each character uploads its glyph and takes 0x490 bytes of the frame's draw list (gp-0x7828, two lists of 0xEAA50 bytes,
in use: gp-0x780c, write pointer gp-0x7800): about 750 letters a frame beside a menu's background. Peaks:
`tools/debug/packets.lua`.

## The patch (`src/text.asm`, assembled by `tools/engine.py`)
- Letters: M PLUS Rounded 1c drawn by `tools/font.py` over the one-byte glyphs, 3-24 px wide; the width table (one byte
  per first byte) stands in the code. Characters outside ASCII take half-width katakana codes (`font.SPECIAL`), which no
  Japanese line uses. Two-byte characters keep 24 px, so Japanese and English mix.
- `DrawLine` replaces both line drawers. Where the game centred by byte count, the `strlen` call gives 0 and the draw
  call goes to `DrawCentred`, which measures pixels; a newline in the text (`[n]` in a choice) makes lines upwards.
- Backlog: `WrapLine` breaks at spaces within 576 px, for the line count (`00136ac0`) and for drawing alike; the copy
  into a 256-byte slot is cut at 253 bytes.
- Spaces are not drawn; a character is left out when the draw list is nearly full (`LIST_LIMIT`).
- Save files keep the original script's positions: `script.md` "Save map".
- The code stands in `0014ee78` (3.4 KB, nothing calls it), strings that outgrow their room in `elf.FREE`.

Budgets per box: `tools/width_gate.py`; shots: `docs/boxes.tsv`, made by `tools/debug/boxes.py` from the marker build.
