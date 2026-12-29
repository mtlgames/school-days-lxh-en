"""The movie and texture inserters' own logic, without the dump."""
import struct
import sys
from pathlib import Path

from PIL import Image

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import gfx_cards  # noqa: E402
import gfx_insert  # noqa: E402
import gfx_opening  # noqa: E402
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
    # the second packet gets an STD buffer size before its stamp: stuffing must not end up after it
    at =out.rfind(b"\0\0\1\xe0") + 4
    out[at:at + 2] = struct.pack(">HBB", struct.unpack_from(">H", out, at)[0] + 2, 0x60, 0x2E)
    slots = movie.video_slots(out)
    out[slots[0][0]:sum(slots[0][:2])] = new[:half]
    out[slots[1][0]:sum(slots[1][:2])] = new[half:]
    size = len(out)
    movie.restamp(out, slots, old, new)
    assert movie.read_stamp(out[slots[0][2][0]:]) == 0  # still picture a's
    # b left that packet: no picture starts there, so it loses its stamp and keeps its payload and length
    assert len(out) == size and [s[2] for s in movie.video_slots(out)][1] is None
    assert [s[:2] for s in movie.video_slots(out)] == [s[:2] for s in slots]


def test_new_times_never_run_backwards():
    def picture(ref, kind):
        return code(0, bytes((ref >> 2, (ref & 3) << 6 | kind << 3)))

    def stream(payloads, stamps):
        out, pack = bytearray(), code(0xBA, b"\x21" + bytes(7))
        for stamp, payload in zip(stamps, payloads):
            packet = stamp + payload
            out += pack + code(0xE0, struct.pack(">H", len(packet)) + packet)
        return out

    frame = lambda t: round(t * 3753.75)
    stamp = lambda pts, dts: movie.write_stamp(3, pts) + movie.write_stamp(1, dts)
    # an open group (I shows third) encoded again as a closed one (I shows first)
    old = [code(0xB8), picture(2, 1), picture(0, 3), picture(1, 3), picture(5, 2), picture(3, 3), picture(4, 3)]
    new = [code(0xB8), picture(0, 1), picture(3, 2), picture(1, 3), picture(2, 3), picture(5, 2), picture(4, 3)]
    stamps = [movie.write_stamp(2, 0), stamp(frame(2), frame(0)), movie.write_stamp(2, frame(0)),
              movie.write_stamp(2, frame(1)), stamp(frame(5), frame(3)), movie.write_stamp(2, frame(3)),
              movie.write_stamp(2, frame(4))]
    out = stream(old, stamps)
    slots = movie.video_slots(out)
    for (at, n, _), payload in zip(slots, new):
        out[at:at + n] = payload
    movie.restamp(out, slots, b"".join(old), b"".join(new))
    times = []
    for _, _, s in movie.video_slots(out)[1:]:
        if s:
            times.append(movie.read_stamp(out[s[0] + (5 if s[1] == 10 else 0):]))
    assert times == sorted(times) and len(times) >= 4


def test_units_split_at_groups_and_count_pictures():
    seq, gop, pic, end = code(0xB3, b"s"), code(0xB8, b"g"), code(0, b"p"), code(0xB7)
    es = seq + gop + pic + pic + gop + pic + end
    first, second = movie.units(es)
    assert (first.start, first.count, first.first) == (0, 2, 0)
    assert es[second.start:second.end] == gop + pic and (second.count, second.first) == (1, 2)


def test_lettering_follows_its_keys():
    keys = gfx_opening.keyframes("10:0,5 20:100,5,0.5", 27)
    assert gfx_opening.between(keys, 15) == (50.0, 5.0, 0.75, 27.0)
    assert gfx_opening.between(keys, 5) == (0.0, 5.0, 1.0, 27)


def test_redrawn_texture_keeps_alpha_but_a_card_mask_follows_the_letters():
    old = Image.new("RGBA", (640, 100), (0, 0, 0, 0))
    old.putpixel((500, 40), (0, 0, 0, 255))  # the black outline of a kanji: same RGB as the cleared card
    new = Image.new("RGBA", (640, 100), (0, 0, 0, 255))  # the exported picture is opaque outside the box
    new.paste((0, 0, 0, 0), gfx_cards.NUMBER)
    new.putpixel((501, 40), (200, 200, 200, 255))
    plain = gfx_insert.merge("bg/x", old, new)
    assert (plain.getpixel((500, 40))[3], plain.getpixel((501, 40))[3]) == (255, 0)
    card = gfx_insert.merge("bg/1_Sub_title_01", old, new)
    assert [card.getpixel(p)[3] for p in ((500, 40), (501, 40), (0, 0))] == [0, 255, 0]
