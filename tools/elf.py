"""Strings of SLPM_670.15 and what refers to them (docs/re/elf.md).

  python -X utf8 tools/elf.py   every string in the text ranges: address, box, bytes to the next one, references"""
import re
import struct
import sys
from pathlib import Path

BASE = 0xFF000  # address - file offset, for code and data
CODE = 0x100000, 0x2003B8
DATA = 0x200400, 0x24E83E
GP = 0x2560F0

# Text the game can show: start, end, box (the groups of script/elf.json)
TEXT = [
    (0x23BA40, 0x23BE30, "msg"), (0x23BF50, 0x23BF68, "msg"), (0x23BF98, 0x23BFB0, "msg"),
    (0x23BFB0, 0x23BFD0, "icon"),  # the save's title in the console's browser
    (0x23BFD0, 0x23C060, "msg"), (0x23C1F0, 0x23C3F0, "msg"), (0x23C658, 0x23C6F0, "msg"),
    (0x23F798, 0x23F918, "ending"), (0x23F918, 0x23F938, "ui"), (0x23F938, 0x23FA10, "ending"),
    (0x23FA38, 0x23FC98, "song"), (0x24E370, 0x24E388, "ui"), (0x24E528, 0x24E538, "ui"),
    (0x24E538, 0x24E550, "speaker"),  # compared with the script's speaker names: must stay equal to them
    (0x24E6B0, 0x24E6D0, "ending"), (0x24E6D0, 0x24E6D4, "ui"),
]
# Japanese the player never sees, with the reason. Function addresses: docs/re/debug.md, "Leftovers"
UNUSED = [
    (0x23AEF8, 0x23AF18, "names from another game, in 001056b0, which nothing calls"),
    (0x23C428, 0x23C4F0, "episode jump, only from the chart screen 00155df0, which never opens"),
    (0x23C560, 0x23C5D8, "speaker names of another game: table 206b50, no reference"),
    (0x23C930, 0x23EE60, "character sets of the name entry 001540e8, which never opens"),
    (0x23EE60, 0x23F460, "scene names of another game: chart screen 00156a34, which never opens"),
    (0x23FA10, 0x23FA30, "mode 6 (0015c308), a leftover that never starts"),
    (0x24E290, 0x24E350, "character sets of the name entry"),
    (0x24E350, 0x24E370, "quotes in the message-code cutter 0012a0b0, which nothing calls"),
    (0x24E390, 0x24E528, "speaker names of another game: table 206b50, no reference"),
    (0x24E550, 0x24E560, "speaker names of another game, compared in 001428c8: no script has them"),
    (0x24E560, 0x24E690, "character sets of the name entry"),
    (0x24E690, 0x24E698, "chart screen 00156a34, which never opens"),
]


# Where strings go that outgrow their room: the character sets of the name entry (UNUSED). tools/debug/warp.lua writes
# its few bytes of script right before
FREE = 0x23D000, 0x23EE60
# The low halves of the addresses 00142070 compares speakers with
SPEAKER_REFS = {0x24E538: 0x142670, 0x24E540: 0x1426A0, 0x24E548: 0x1426C8}


def strings(x):
    """[(address, box, bytes, room)] of TEXT; room = bytes up to the next string, NULs included."""
    return [(start + m.start(), box, m.group().rstrip(b"\0"), len(m.group()))
            for start, end, box in TEXT for m in re.finditer(rb"[^\0]+\0+", x[start - BASE:end - BASE])]


def references(x):
    """{address: [(kind, address of the word or instruction)]}: "ptr" a pointer word in the data, "gp" gp + offset,
    "hi" a lui with its addiu, load or store (the address of the second instruction).
    shortcut: a lui is followed in a straight line to the next return, branches ignored; use Ghidra where it matters."""
    out = {}
    for a in range(DATA[0], DATA[1] - 3, 4):
        v, = struct.unpack_from("<I", x, a - BASE)
        if DATA[0] <= v < DATA[1]:
            out.setdefault(v, []).append(("ptr", a))
    hi = {}
    for a in range(*CODE, 4):
        w, = struct.unpack_from("<I", x, a - BASE)
        op, rs, rt, imm = w >> 26, w >> 21 & 31, w >> 16 & 31, w & 0xFFFF
        low = imm - (imm >> 15 << 16)
        if op == 15:  # lui
            hi[rt] = imm << 16
            continue
        if op == 9 or op >= 32:  # addiu, loads and stores
            if rs == 28:
                out.setdefault(GP + low, []).append(("gp", a))
            elif rs in hi:
                out.setdefault(hi[rs] + low, []).append(("hi", a))
        if w == 0x03E00008:  # jr ra
            hi = {}
        elif op == 0:
            hi.pop(w >> 11 & 31, None)
        elif 8 <= op < 40:
            hi.pop(rt, None)
    return out


def main():
    x = (Path(__file__).resolve().parents[1] / "work/disc/SLPM_670.15").read_bytes()
    refs = references(x)
    for a, box, s, room in strings(x):
        print(f"{a:x}\t{box}\t{room}\t{s.decode('cp932')}\t" + " ".join(f"{k}:{r:x}" for k, r in refs.get(a, [])))


if __name__ == "__main__":
    sys.exit(main())
