"""Debug tool: save editor and viewer time codes, on made-up data."""
import struct
import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools/debug"))
import save  # noqa: E402
import viewer  # noqa: E402


def blank(used=True):
    data = bytearray(save.SUM + 4)
    struct.pack_into("<I", data, 0, 0x6C7)
    data[save.SLOTS] = used
    struct.pack_into("<I", data, save.SUM, 0xFE54DE55)  # as the game wrote it for 0x6C7
    return bytes(data)


def test_edit_fills_every_slot_and_keeps_the_checksum():
    out = save.edit(blank(), title="最終話", script=7, fill=True, endings=True)
    assert struct.unpack_from("<I", out, save.SUM)[0] == save.checksum(out)
    for i in range(save.COUNT):
        s = out[save.SLOTS + i * save.SLOT:][:save.SLOT]
        assert s[0] == 1 and s[save.SCRIPT] == 7 and s[save.TITLE:].startswith("最終話".encode("cp932") + b"\0")
    assert struct.unpack_from("<I", out, save.ENDINGS)[0] == 0x07FFFFFF


def test_edit_refuses_bad_input():
    with pytest.raises(ValueError):
        save.edit(blank(used=False))
    with pytest.raises(ValueError):
        save.edit(b"\1" + blank()[1:])
    with pytest.raises(ValueError):
        save.edit(blank(), title="長" * 32)


def test_clock_counts_60ths_of_24_fps_time_codes():
    assert viewer.clock(b"00:22:12\0", 0) == 22 * 60 + 30
    assert viewer.clock(b"01:00:00\0", 0) == 3600
