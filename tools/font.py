"""The proportional Latin letters: drawn from assets/fonts into the game's one-byte glyphs of GAKU_M.FNT (docs/re/font.md).

  python -X utf8 tools/font.py OUT.png           every one-byte glyph with its width, for a look
  python -X utf8 tools/font.py width TEXT ...    pixels of each text at scale 1

widths() is also the table the assembly patch reads (src/text.asm): bit 7 = first byte of a two-byte character."""
import sys
from functools import cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
TTF = ROOT / "assets/fonts/MPLUSRounded1c-Medium.ttf"
CELL = 24
SIZE, SQUEEZE, BASE = 22, 0.90, 19  # em in pixels, horizontal scale, baseline row
OVER = 8  # supersampling
LEVELS = ((0.72, 1), (0.40, 2), (0.14, 3))  # coverage -> the font's levels: 1 solid, 2 half, 3 faint, 0 clear
TWO_BYTE = 24
SPACE = 6
DIGIT = 11  # digits share one width: clocks and percentages must not jump

# Characters outside ASCII on the bytes the half-width katakana had; no Japanese line of the game uses those
SPECIAL = "“”‘’—–é♪♥×～•«»©èêñ★☆→"
TO_KANA = {ord(c): chr(0xFF61 + i) for i, c in enumerate(SPECIAL)}
CHARS = {b: chr(b) for b in range(0x21, 0x7F)} | {0xA1 + i: c for i, c in enumerate(SPECIAL)}


def latin(s):
    """English text ready for .encode("cp932"): special characters moved to their one-byte codes."""
    if bad := [c for c in s if 0xFF61 <= ord(c) <= 0xFF9F]:
        raise ValueError(f"half-width katakana {bad} in {s!r}: those codes hold other glyphs now")
    return s.replace("…", "...").translate(TO_KANA)


def index(byte):
    """The font's glyph for a one-byte character, as the game computes it (001057e8)."""
    return byte + (0x2AD if byte >= 0x80 else 0x2CF)


@cache
def glyphs():
    """{byte: (width, 576 levels)}"""
    font = ImageFont.truetype(TTF, SIZE * OVER)
    out = {0x20: (SPACE, [0] * CELL * CELL)}
    for byte, char in CHARS.items():
        advance = max(3, round(font.getlength(char) * SQUEEZE / OVER))
        if char.isdigit():
            advance = DIGIT
        big = Image.new("L", (round(2 * CELL * OVER / SQUEEZE), CELL * OVER))
        left = (advance / SQUEEZE - font.getlength(char) / OVER) / 2 * OVER
        ImageDraw.Draw(big).text((left, BASE * OVER), char, 255, font, anchor="ls")
        small = big.resize((2 * CELL, CELL), Image.Resampling.BOX)
        ink = small.getbbox()
        if ink[2] > CELL or advance > CELL:
            raise ValueError(f"{char!r}: {ink[2]} px of ink, {advance} px wide: the cell has {CELL}")
        cover = small.crop((0, 0, CELL, CELL)).tobytes()
        out[byte] = advance, [next((v for low, v in LEVELS if p >= low * 255), 0) for p in cover]
    return out


@cache
def widths():
    """256 bytes: pixels per character at scale 1, by first byte."""
    table = bytearray([12] * 256)
    for b in range(256):
        if 0x81 <= b < 0xA0 or 0xE0 <= b < 0xFD:
            table[b] = 0x80 | TWO_BYTE
    for b, (w, _) in glyphs().items():
        table[b] = w
    return bytes(table)


def width(text):
    """Pixels of one line of encoded text (bytes) at scale 1."""
    table, i, total = widths(), 0, 0
    while i < len(text):
        w = table[text[i]]
        total += w & 0x7F
        i += 1 + (w >> 7)
    return total


def patch(fnt):
    """GAKU_M.FNT with the letters drawn in. Two glyphs share a 288-byte cell: the low and the high bits of a nibble."""
    out = bytearray(fnt)
    for byte, (_, levels) in glyphs().items():
        g = index(byte)
        shift = 2 * (g & 1)
        for i, v in enumerate(levels):
            at, s = g // 2 * 288 + i // 2, 4 * (i & 1) + shift
            out[at] = out[at] & ~(3 << s) & 0xFF | v << s
    return bytes(out)


def main(argv):
    if argv[0] == "width":
        for t in argv[1:]:
            print(width(latin(t).encode("cp932")), t)
        return
    zoom, cols = 3, 24
    items = sorted(glyphs().items())
    sheet = Image.new("L", (cols * 26, (len(items) + cols - 1) // cols * 26), 60)
    for i, (_, (w, levels)) in enumerate(items):
        x, y = i % cols * 26, i // cols * 26
        sheet.paste(30, (x, y, x + w, y + CELL))
        for p, v in enumerate(levels):
            if v:
                sheet.putpixel((x + p % CELL, y + p // CELL), (0, 255, 170, 90)[v])
    sheet.resize((sheet.width * zoom, sheet.height * zoom), Image.Resampling.NEAREST).save(argv[0])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) if len(sys.argv) > 1 else __doc__)
