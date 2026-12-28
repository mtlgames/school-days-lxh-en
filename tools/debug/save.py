"""Save editor for a game-written card (docs/re/debug.md, "Save data").

    python -X utf8 tools/debug/save.py IN.ps2 OUT.ps2 [--title TEXT] [--script NUM] [--fill] [--endings]
    python -X utf8 tools/debug/save.py IN.ps2                      list the used slots

Edits the first save (page 001, row 1). --fill then copies it over every slot, each with the widest date; --endings marks all endings as seen.
"""
import argparse
import struct
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))
from mc import Card  # noqa: E402

FILE = "BISLPM-67015/BISLPM-67015"
SLOTS, SLOT, COUNT = 0x84, 0x118, 230
DATE, SCRIPT, TITLE, TITLE_SIZE = 0x04, 0x44, 0xC8, 0x40
ENDINGS, SUM = 0x80, 0xFC14


def checksum(data):
    """The game adds up word 0 for every word: a bug in its loop, so only word 0 counts."""
    return ~(struct.unpack_from("<I", data)[0] * 0x3F06) & 0xFFFFFFFF


def edit(data, title=None, script=None, fill=False, endings=False):
    data = bytearray(data)
    if len(data) != SUM + 4 or checksum(data) != struct.unpack_from("<I", data, SUM)[0]:
        raise ValueError("not a School Days LxH save, or a damaged one")
    first = SLOTS
    if not data[first]:
        raise ValueError("the first slot (page 001, row 1) is empty: save there in the game first")
    if title is not None:
        raw = title.encode("cp932")
        if len(raw) >= TITLE_SIZE:
            raise ValueError(f"--title: at most {TITLE_SIZE - 1} bytes")
        data[first + TITLE:first + TITLE + TITLE_SIZE] = raw.ljust(TITLE_SIZE, b"\0")
    if script is not None:
        struct.pack_into("<I", data, first + SCRIPT, script)
    if fill:
        data[first + DATE:first + DATE + 8] = bytes([0, 0x58, 0x58, 0x23, 0, 0x28, 0x12, 0x28])  # BCD: s m h - d m y
        one = data[first:first + SLOT]
        for i in range(COUNT):
            data[SLOTS + i * SLOT:SLOTS + (i + 1) * SLOT] = one
    if endings:
        struct.pack_into("<I", data, ENDINGS, 0x07FFFFFF)
    return bytes(data)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("card")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--title")
    ap.add_argument("--script", type=int)
    ap.add_argument("--fill", action="store_true")
    ap.add_argument("--endings", action="store_true")
    a = ap.parse_args()
    card = Card(a.card)
    data = card.read(FILE)
    if not a.out:
        for i in range(COUNT):
            s = data[SLOTS + i * SLOT:SLOTS + (i + 1) * SLOT]
            if s[0]:
                print(i, "script", struct.unpack_from("<I", s, SCRIPT)[0], "layer", s[0x10] + 1, "date", s[4:12].hex(),
                      s[TITLE:TITLE + TITLE_SIZE].split(b"\0")[0].decode("cp932", "replace"))
        return
    card.write(FILE, edit(data, a.title, a.script, a.fill, a.endings))
    card.save(a.out)


if __name__ == "__main__":
    main()
