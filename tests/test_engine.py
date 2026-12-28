"""The proportional text patch: where it writes, the letters in the font, and saves that survive longer scripts."""
import re
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import disc  # noqa: E402
import elf  # noqa: E402
import engine  # noqa: E402
import font  # noqa: E402
import scn  # noqa: E402
import script_text  # noqa: E402
import width_gate  # noqa: E402

needs_dump = pytest.mark.skipif(not disc.ISO.exists(), reason="needs the dump in rom/")
CAVE = 0x14EE78, 0x14FBF0  # sndmenu.spc's opener, which nothing calls


@needs_dump
def test_patch_writes_only_its_hooks_and_the_cave():
    x = engine.original(engine.ELF)
    new = engine.patch_elf(x)
    assert len(new) == len(x)
    changed = [i + elf.BASE for i in range(0, len(x), 4) if x[i:i + 4] != new[i:i + 4]]
    outside = [a for a in changed if not CAVE[0] <= a < CAVE[1]]
    assert len(outside) == 36 + 2 * 3 + 4 + 2 + 2 * 2 + 12  # centred calls, line drawers, backlog, loads, saves, yes/no
    assert all(elf.CODE[0] <= a < elf.CODE[1] for a in outside)
    assert new[CAVE[0] - elf.BASE:][:256] == font.widths()


@needs_dump
def test_letters_leave_the_japanese_alone():
    old = engine.original(engine.FONT)
    new = font.patch(old)
    mine = {font.index(b) for b in font.glyphs()}

    def glyph(f, g):
        cell = f[g // 2 * 288:g // 2 * 288 + 288]
        return bytes(v >> (2 * (g & 1)) & 0x33 for v in cell)

    assert all(glyph(old, g) == glyph(new, g) for g in range(8192) if g not in mine)
    assert min(mine) == 0x2EF and max(mine) < 940  # rows 8 to 10 of JIS X 0208, which has nothing there


def test_width_counts_two_byte_characters_once():
    assert font.width("誠a".encode("cp932")) == 24 + font.widths()[ord("a")]
    assert font.width(font.latin("…é").encode("cp932")) == 3 * font.widths()[ord(".")] + font.widths()[0xA7]
    with pytest.raises(ValueError):
        font.latin("ｱ")


@needs_dump
def test_save_positions_go_there_and_back():
    """The table the engine reads: each instruction of the original finds itself in the longer script, and back."""
    raw = next(s[3] for s in script_text.originals() if s[2] == "2_01_H06.zpk")
    x = disc.unlzss(raw)
    es = script_text.entries("s1_9", x)
    text = {e["id"]: (re.sub(r"[^\[\]next]+", "Some English, longer.", e["jp"]), None) for e in es}
    y = script_text.apply("s1_9", x, text, {})
    table = scn.savemap(y)
    assert table and not scn.savemap(x) and not scn.savemap(disc.unlzss(raw))

    def mapped(at, way):  # src/text.asm MapPosition
        delta = 0
        for old, new in table:
            pair = (old, new) if way == "load" else (new, old)
            if at + 1 < pair[0]:
                break
            delta = pair[1] - pair[0]
        return at + delta

    old, new = scn.parse(x)[0], scn.parse(y)[0]
    assert len(old) == len(new)
    for (p, _, _), (q, _, _) in zip(old, new):
        assert mapped(p, "load") == q and mapped(q, "save") == p
        assert mapped(q - 1, "save") == p - 1  # noted right after a load


@needs_dump
def test_elf_strings_move_and_speakers_share_their_room():
    x = script_text.original_elf()
    long = "An ending name much longer than its room"
    out = script_text.apply_elf(x, {"23f798": (long, None), "24e538": ("Makoto", None), "24e540": ("Sekai", None),
                                    "24e548": ("Kotonoha", None)})

    def at(a):
        return out[a - elf.BASE:out.index(0, a - elf.BASE)].decode("cp932")

    assert at(struct.unpack_from("<I", out, 0x208588 - elf.BASE)[0]) == long
    names = [at(0x250000 + struct.unpack_from("<h", out, ref - elf.BASE)[0]) for ref in elf.SPEAKER_REFS.values()]
    assert names == ["Makoto", "Sekai", "Kotonoha"]
    assert out[0x24E550 - elf.BASE:] == x[0x24E550 - elf.BASE:]


def test_width_gate_sees_what_does_not_fit():
    assert not width_gate.problems("Short.[n]Lines.", "sub")
    assert width_gate.problems("W" * 60, "sub") and width_gate.problems("a[n]b[n]c", "sub")
    assert width_gate.problems("x" * 300, "log") and not width_gate.problems("x" * 253, "log")
    assert not width_gate.problems("i" * 63, "ending") and width_gate.problems("i" * 64, "ending")
    assert width_gate.problems("？", "unknown") and not width_gate.problems("?", "unknown")
