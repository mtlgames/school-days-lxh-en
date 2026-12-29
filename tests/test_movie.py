"""The movie and texture inserters' own logic, without the dump."""
import struct
import sys
from pathlib import Path

from PIL import Image

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import gfx_insert  # noqa: E402
import movie  # noqa: E402


def code(c, body=b""):
    return b"\0\0\1" + bytes([c]) + body


def test_video_slots_skip_pack_and_packet_headers():
    pack = code(0xBA, b"\x21" + bytes(7))
    video = b"\x0f" + b"abc"
    stream = pack + code(0xE0, struct.pack(">H", len(video)) + video) + bytes(5) + code(0xB9)
    assert [stream[o:o + n] for o, n, _ in movie.video_slots(stream)] == [b"abc"]


def test_a_stamp_reads_back():
    for t in (0, 3758, 2**32 + 12345):
        stamp = movie.write_stamp(2, t)
        assert stamp[0] >> 4 == 2 and movie.read_stamp(stamp) == t


def test_packet_times_follow_the_picture_that_moved():
    def picture(ref, kind):
        return code(0, bytes((ref >> 2, (ref & 3) << 6 | kind << 3)))

    def stream(*payloads):
        out, pack = b"", code(0xBA, b"\x21" + bytes(7))
        for i, payload in enumerate(payloads):
            packet = movie.write_stamp(2, 1000 * i) + payload
            out += pack + code(0xE0, struct.pack(">H", len(packet)) + packet)
        return bytearray(out)

    a, b = picture(0, 1), picture(1, 2)
    old, new = code(0xB8) + a + bytes(6) + b + bytes(6), code(0xB8) + a + bytes(2) + b + bytes(10)
    half = len(code(0xB8) + a) + 6
    out = stream(old[:half], old[half:])
    slots = movie.video_slots(out)
    out[slots[0][0]:sum(slots[0][:2])] = new[:half]
    out[slots[1][0]:sum(slots[1][:2])] = new[half:]
    movie.restamp(out, slots, old, new)
    assert movie.read_stamp(out[slots[0][2][0]:]) == 0  # still picture a's
    assert movie.read_stamp(out[slots[1][2][0]:]) == 1000  # b left that packet: its old time stays, unused


def test_units_split_at_groups_and_count_pictures():
    seq, gop, pic, end = code(0xB3, b"s"), code(0xB8, b"g"), code(0, b"p"), code(0xB7)
    es = seq + gop + pic + pic + gop + pic + end
    first, second = movie.units(es)
    assert (first.start, first.count, first.first) == (0, 2, 0)
    assert es[second.start:second.end] == gop + pic and (second.count, second.first) == (1, 2)


def test_redrawn_texture_keeps_alpha_but_a_card_mask_follows_the_letters():
    old = Image.new("RGBA", (2, 1), (0, 0, 0, 0))
    new = Image.new("RGBA", (2, 1), (0, 0, 0, 255))
    new.putpixel((1, 0), (200, 200, 200, 255))
    assert [p[3] for p in gfx_insert.merge("bg/x", old, new).getdata()] == [0, 0]
    assert [p[3] for p in gfx_insert.merge("bg/1_Sub_title_01", old, new).getdata()] == [0, 200]
