"""English lettering in the movies, as build edits: {"MV.AFS": {entry: bytes}, "MV2.AFS": {...}}.

  python -X utf8 tools/movie.py            renders every movie to work/cache/movie/ (kept until the inputs change)

Each movie keeps its size and its program-stream packets. Only the groups of pictures that show lettering (and
the one after each, which predicts from it) are encoded again, no larger than before, the rest of their place
zero-filled, and packet times follow the pictures that move inside a group. So no packet, archive or directory
moves."""
import bisect
import collections
import hashlib
import os
import struct
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

import disc
import gfx
import gfx_credits
import gfx_opening

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "work/cache/movie"
WORKERS = os.cpu_count() or 4
Unit = collections.namedtuple("Unit", "start end first count")  # bytes of the video stream; display frames


def video_slots(d):
    """[(offset, length, stamp)] of the video payload of every PES packet of the program stream d. stamp: where its
    PTS (5 bytes) or PTS and DTS (10) start, with their number of bytes, or None."""
    i, slots = 0, []
    while i + 4 <= len(d):
        if d[i:i + 3] != b"\0\0\1":
            i += 1
            continue
        sid = d[i + 3]
        if sid == 0xBA:
            n = 12 if d[i + 4] >> 4 == 2 else 14 + (d[i + 13] & 7)
        elif sid == 0xB9:
            n = 4
        else:
            n = 6 + struct.unpack_from(">H", d, i + 4)[0]
        if sid == 0xE0:
            p = i + 6
            while d[p] == 0xFF:
                p += 1
            if d[p] >> 6 == 1:  # STD buffer size
                p += 2
            size = {2: 5, 3: 10}.get(d[p] >> 4)
            stamp = (p, size) if size else None
            p += size or 1  # else the 0x0F marker
            slots.append((p, i + n - p, stamp))
        i += n
    return slots


def read_stamp(b):
    return (b[0] >> 1 & 7) << 30 | b[1] << 22 | (b[2] >> 1) << 15 | b[3] << 7 | b[4] >> 1


def write_stamp(mark, t):
    return bytes((mark << 4 | (t >> 30) << 1 | 1, t >> 22 & 255, (t >> 14 & 254) | 1, t >> 7 & 255, (t << 1 & 254) | 1))


def pictures(es):
    """(offset, display index, type) of every picture, in decode order; type 3 is a B picture."""
    out, first, count = [], 0, 0
    for p, c in codes(es):
        if c == 0xB8:
            first, count = first + count, 0
        elif c == 0:
            out.append((p, first + (es[p + 4] << 2 | es[p + 5] >> 6), es[p + 5] >> 3 & 7))
            count += 1
    return out


def restamp(out, slots, old, new):
    """Give each stamped packet of out whose video changed the times of the picture that now starts in it first:
    players take a packet's times for that picture. A packet where none starts, or one with room for a PTS only
    where the DTS differs, loses its stamp (stuffing, same length). old, new: the video stream before and after."""
    starts = list(np.cumsum([0] + [length for _, length, _ in slots]))
    before, after = pictures(old), pictures(new)

    def first(pics, offsets, k):
        n = bisect.bisect_left(offsets, starts[k])
        return n if n < len(pics) and offsets[n] < starts[k + 1] else None

    was, now = [p for p, *_ in before], [p for p, *_ in after]
    times = {}  # display index -> the original's PTS
    for k, (_, _, stamp) in enumerate(slots):
        n = first(before, was, k)
        if stamp and n is not None:
            times[before[n][1]] = read_stamp(out[stamp[0]:stamp[0] + 5])
    known = sorted(times)

    def time(i):  # between its stamped neighbours', or whole frames past the last
        if i > known[-1]:
            return round(times[known[-1]] + (i - known[-1]) * 90000 * 1001 / 24000)
        return round(float(np.interp(i, known, [times[j] for j in known])))

    for k, (_, _, stamp) in enumerate(slots):
        if not stamp or old[starts[k]:starts[k + 1]] == new[starts[k]:starts[k + 1]]:
            continue
        at, size = stamp
        n = first(after, now, k)
        if n is not None:
            _, display, kind = after[n]
            shown = time(display)
            # the movies' own rule: a reference picture decodes at the time of the frame with its decode number
            decoded = shown if kind == 3 else time(n)
            if size == 10:
                out[at:at + 10] = write_stamp(3, shown) + write_stamp(1, decoded)
                continue
            if decoded == shown:
                out[at:at + 5] = write_stamp(2, shown)
                continue
        unstamp(out, at, size)


def unstamp(out, at, size):
    """Replace the size stamp bytes at at with stuffing and the no-stamp marker. Stuffing comes before the STD
    buffer field, so that field moves up to the marker."""
    p = out.rfind(b"\0\0\1\xe0", 0, at) + 6
    while out[p] == 0xFF:
        p += 1
    std = bytes(out[p:at])
    assert not std or len(std) == 2 and std[0] >> 6 == 1, (at, std)
    out[p:at + size] = b"\xff" * (size - 1) + std + b"\x0f"


def codes(es):
    p = es.find(b"\0\0\1")
    while p >= 0 and p + 3 < len(es):
        yield p, es[p + 3]
        p = es.find(b"\0\0\1", p + 3)


def units(es):
    """The groups of pictures, each from its sequence header (if it has one) to the next group or the end code."""
    out, start, seq, count, total, gop = [], None, None, 0, 0, False
    for p, c in codes(es):
        if c in (0xB3, 0xB8, 0xB7):
            if gop:
                out.append(Unit(start, p, total, count))
                total += count
                gop, seq = False, None
            if c == 0xB3:
                seq = p
            elif c == 0xB8:
                start, count, gop = seq if seq is not None else p, 0, True
        elif c == 0:
            count += 1
    if gop:
        out.append(Unit(start, len(es), total, count))
    return out


def sequence_header(es):
    """The first sequence header of es, with its quantiser matrices."""
    start = es.index(b"\0\0\1\xb3")
    return es[start:es.index(b"\0\0\1", start + 4)]


def spread_zeros(gop, room):
    """Distribute (room - len(gop)) zero stuffing bytes across all pictures in the GOP so no single picture
    (especially the last one) grows large enough to overflow CRI Sofdec's read buffer (SFD ERROR FF000F1C)."""
    pad = room - len(gop)
    if pad <= 0:
        return bytes(gop)
    pics = [p for p, c in codes(gop) if c == 0]
    if not pics:
        return bytes(gop).ljust(room, b"\0")
    prefix = gop[:pics[0]]
    chunks = [gop[a:b] for a, b in zip(pics, pics[1:] + [len(gop)])]
    sizes = [len(c) for c in chunks]
    lo, hi = min(sizes), max(sizes) + pad
    while lo < hi:
        mid = (lo + hi) // 2
        if sum(max(0, mid - s) for s in sizes) >= pad:
            hi = mid
        else:
            lo = mid + 1
    extras = [max(0, lo - 1 - s) for s in sizes]
    rem = pad - sum(extras)
    for i in range(len(extras)):
        if rem > 0 and sizes[i] + extras[i] < lo:
            extras[i] += 1
            rem -= 1
    for i in range(rem):
        extras[i % len(extras)] += 1
    out = bytearray(prefix)
    for c, e in zip(chunks, extras):
        out.extend(c)
        out.extend(b"\0" * e)
    assert len(out) == room
    return bytes(out)


def encode(frames, w, h, rate, head, old, tail):
    """frames (yuv420p) as one group of pictures of exactly len(old) bytes, with the movie's frame size (head, its
    sequence header) and old's time code. It has its own sequence header with the default matrices (the movie's
    are too fine to make a group smaller with); tail, head or nothing, follows the zero fill for a group after it
    that is not encoded again and has no header of its own."""
    room = len(old) - len(tail)
    for q in (2, 3, 4, 5, 6, 8, 10, 13, 16, 20, 25, 31):
        new = subprocess.run(
            ["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{w}x{h}", "-r", rate,
             "-i", "-", "-c:v", "mpeg1video", "-g", "600", "-bf", "2", "-flags", "+cgop", "-sc_threshold",
             "1000000000", "-q:v", str(q), "-threads", "1", "-f", "mpeg1video", "-"],
            input=b"".join(frames), capture_output=True, check=True).stdout
        new = bytearray(new.removesuffix(b"\0\0\1\xb7"))
        if len(new) <= room:
            break
    else:
        raise ValueError(f"{len(frames)} frames don't fit in {room} bytes")
    assert sum(c == 0 for _, c in codes(new)) == len(frames)
    seq, gop = new.index(b"\0\0\1\xb3") + 4, new.index(b"\0\0\1\xb8") + 4
    new[seq:seq + 4] = head[4:8]  # width, height, aspect, rate
    new[seq + 4:seq + 7] = head[8:11]  # bitrate, marker, vbv_buffer_size
    new[seq + 7] = head[11] & ~3  # keep vbv/constrained, clear custom quantiser matrix flags
    was = old.index(b"\0\0\1\xb8") + 4  # keep the time code: 25 bits
    new[gop:gop + 3] = old[was:was + 3]
    new[gop + 3] = new[gop + 3] & 0x7F | old[was + 3] & 0x80
    return spread_zeros(new, room) + tail, q


def to_yuv(rgb):
    """BT.601 limited-range planes of a float RGB array (0..255)."""
    r, g, b = (rgb[..., i] / 255 for i in range(3))
    return (16 + 65.481 * r + 128.553 * g + 24.966 * b,
            128 - 37.797 * r - 74.203 * g + 112 * b,
            128 + 112 * r - 93.786 * g - 18.214 * b)


def half(a):
    return (a[0::2, 0::2] + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2]) / 4


def blend(frame, layers, w, h):
    """A yuv420p frame with the (RGBA image, x, y) layers over it; a layer may reach past the frame."""
    over = Image.new("RGBA", (w, h))
    for im, x, y in layers:
        sheet = Image.new("RGBA", (w, h))
        sheet.paste(im, (x, y))
        over.alpha_composite(sheet)
    a = np.asarray(over, dtype=np.float32)
    alpha = a[..., 3] / 255
    planes = np.frombuffer(frame, np.uint8).astype(np.float32)
    y, u, v = planes[:w * h].reshape(h, w), *planes[w * h:].reshape(2, h // 2, w // 2)
    yy, uu, vv = to_yuv(a)
    ha = half(alpha)
    weight = np.maximum(ha, 1e-6)
    out = [y * (1 - alpha) + yy * alpha]
    out += [c * (1 - ha) + half(new * alpha) / weight * ha for c, new in ((u, uu), (v, vv))]
    return b"".join(np.clip(np.rint(p), 0, 255).astype(np.uint8).tobytes() for p in out)


def probe(path):
    """(width, height, [presentation time of each frame in display order])"""
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height:frame=best_effort_timestamp_time","-of", "csv=p=0", str(path)],
                         capture_output=True, text=True, check=True).stdout.split()
    size = next(line for line in out if "," in line.rstrip(","))
    times = []
    for line in out:
        if line is not size:  # a frame or two have no timestamp: they follow the one before
            t = line.rstrip(",")
            times.append(times[-1] + 1001 / 24000 if t == "N/A" else float(t))
    w, h = map(int, size.rstrip(",").split(","))
    return w, h, times


def letter(data, layers):
    """data with lettering: layers(frame number, time, frame count) -> [(RGBA, x, y)] for that frame."""
    CACHE.mkdir(parents=True, exist_ok=True)
    src = CACHE / "source.sfd"
    src.write_bytes(data)
    slots = video_slots(data)
    es = b"".join(data[o:o + n] for o, n, _ in slots)
    gops = units(es)
    w, h, times = probe(src)
    n = sum(u.count for u in gops)
    assert n == len(times), (n, len(times))
    hit = {i for i, u in enumerate(gops) if any(layers(f, times[f], n) for f in range(u.first, u.first + u.count))}
    hit |= {i + 1 for i in hit if i + 1 < len(gops)}
    head = sequence_header(es)
    size = w * h * 3 // 2
    new, qs = bytearray(es), collections.Counter()
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(src), "-map", "0:v:0", "-fps_mode", "passthrough",
                            "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"], stdout=subprocess.PIPE)
    with ThreadPoolExecutor(WORKERS) as pool:
        jobs = collections.deque()

        def collect():
            u, job = jobs.popleft()
            new[u.start:u.end], q = job.result()
            qs[q] += 1

        for i, u in enumerate(gops):
            frames = [dec.stdout.read(size) for _ in range(u.count)]
            assert all(len(f) == size for f in frames)
            if i not in hit:
                continue
            for k, f in enumerate(range(u.first, u.first + u.count)):
                over = layers(f, times[f], n)
                if over:
                    frames[k] = blend(frames[k], over, w, h)
            plain = i + 1 < len(gops) and i + 1 not in hit and es[gops[i + 1].start:][:4] != b"\0\0\1\xb3"
            jobs.append((u, pool.submit(encode, frames, w, h, "24000/1001", head, es[u.start:u.end],
                                        head if plain else b"")))
            if len(jobs) > 2 * WORKERS:
                collect()
        while jobs:
            collect()
    assert not dec.stdout.read(1) and dec.wait() == 0
    src.unlink()
    assert len(new) == len(es)
    out, at = bytearray(data), 0
    for o, length, _ in slots:
        out[o:o + length] = new[at:at + length]
        at += length
    restamp(out, slots, es, bytes(new))
    print(f"  {len(hit)} of {len(gops)} groups encoded again, q: {dict(sorted(qs.items()))}", flush=True)
    return bytes(out)


def opening():
    table = gfx_opening.rows()
    return lambda f, t, n: gfx_opening.layers(table, f)


def staffroll():
    im = Image.open(gfx.GFX / "out/opening/staffroll_01.png").convert("RGBA")

    def layers(f, t, n):
        y = round(427 - 42 * t)  # the Japanese line's own path, 8 px above its glyphs
        return [(im, 220, y)] if -im.height < y < 352 else []
    return layers


def credits(strip):
    im = Image.open(gfx.GFX / f"out/credits/{strip}.png").convert("RGBA")

    def layers(f, t, n):
        y = round(f * (im.height - 352) / (n - 1))
        return [(im.crop((0, y, 640, y + 352)), 0, 0)]
    return layers


def movies():
    """[(archive, entry index, layer maker, its input files)]"""
    out_op = [gfx.GFX / "opening.tsv", Path(gfx_opening.__file__), *sorted((gfx.GFX / "out/opening").glob("op??.png"))]
    boat = gfx.GFX / "out/opening/staffroll_01.png"
    jobs = [("MV.AFS", 0, opening, out_op), ("MV2.AFS", 0, opening, out_op),
            ("MV.AFS", 836, staffroll, [boat])]
    for row in (gfx.GFX / "endings.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        a, b = map(int, row.split("\t")[0].split(","))
        strip = gfx.GFX / f"out/credits/{a}.png"
        for arc, index in (("MV2.AFS", a), ("MV.AFS" if b == 821 else "MV2.AFS", b)):
            jobs.append((arc, index, lambda a=a: credits(a), [strip]))
    return jobs


def edits():
    gfx_opening.render()
    gfx_credits.render()
    CACHE.mkdir(parents=True, exist_ok=True)
    edits = {"MV.AFS": {}, "MV2.AFS": {}}
    tool = Path(__file__).read_bytes()
    with disc.ISO.open("rb") as f:
        fs = disc.files(f)
        entries = {arc: disc.afs(f, fs[arc][0]) for arc in edits}
        for arc, index, make, inputs in movies():
            name, off, size = entries[arc][index]
            data = disc.read(f, fs[arc][0], size, off)
            key = hashlib.sha1(tool + data + b"".join(p.read_bytes() for p in inputs)).hexdigest()
            cached = CACHE / f"{key}.sfd"
            if not cached.exists():
                print(f"movie {arc} {index} {name}", flush=True)
                part = cached.with_suffix(".part")
                part.write_bytes(letter(data, make()))
                part.replace(cached)
            edits[arc][index] = cached.read_bytes()
            assert len(edits[arc][index]) == size
    return edits


if __name__ == "__main__":
    print({arc: sorted(e) for arc, e in edits().items()})
