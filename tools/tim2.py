"""TIM2 pictures inside the game's .spc containers.

  python -X utf8 tools/tim2.py DIR OUT [NAME...]   every picture of DIR/*.spc (or the named files) as OUT/<file>.<n>.png"""
import struct
import sys
from pathlib import Path

from PIL import Image


def parts(data):
    """[(offset, size)] of a .spc container: 16-byte records, the first offset ends the table."""
    if data[:4] == b"TIM2":
        return [(0, len(data))]
    count = struct.unpack_from("<I", data)[0] // 16
    out = [struct.unpack_from("<2I", data, i * 16) for i in range(count)]
    # some containers leave the size 0: the picture then runs to the next offset
    ends = [o for o, _ in out[1:]] + [len(data)]
    return [(o, s or end - o) for (o, s), end in zip(out, ends)]


def decode(t):
    """First picture of one TIM2 as an RGBA image."""
    assert t[:4] == b"TIM2", t[:8]
    base = 16 if t[5] == 0 else 128
    _, clut_size, img_size, head, colors, _, _, clut_type, img_type, w, h = struct.unpack_from("<IIIHHBBBBHH", t, base)
    pix = t[base + head:base + head + img_size]
    if img_type == 3:
        rgba = bytearray(pix[:w * h * 4])
        rgba[3::4] = bytes(min(a * 2, 255) for a in rgba[3::4])
        return Image.frombytes("RGBA", (w, h), bytes(rgba))
    if img_type == 2:
        return Image.frombytes("RGB", (w, h), pix[:w * h * 3]).convert("RGBA")
    clut = t[base + head + img_size:base + head + img_size + clut_size]
    size = {1: 2, 2: 3, 3: 4}[clut_type & 0x3F]
    pal = []
    for i in range(colors):
        c = clut[i * size:(i + 1) * size]
        if size == 2:
            v = c[0] | c[1] << 8
            pal.append(((v & 31) * 8, (v >> 5 & 31) * 8, (v >> 10 & 31) * 8, 255 if v >> 15 else 0))
        else:
            pal.append((c[0], c[1], c[2], min(c[3] * 2, 255) if size == 4 else 255))
    if img_type == 5:
        if not clut_type & 0x80:  # CSM1: the two middle blocks of every 32 colours are swapped
            pal = [pal[(i & ~0x18) | (i & 8) << 1 | (i & 16) >> 1] for i in range(len(pal))]
        idx = pix[:w * h]
    elif img_type == 4:
        idx = bytes(n for b in pix[:w * h // 2] for n in (b & 15, b >> 4))
    else:
        raise ValueError(f"TIM2 image type {img_type}")
    return Image.frombytes("RGBA", (w, h), b"".join(bytes(pal[i]) for i in idx))


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    src, out = Path(argv[0]), Path(argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for f in [src / n for n in argv[2:]] or sorted(src.glob("*.spc")):
        data = f.read_bytes()
        for i, (off, size) in enumerate(parts(data)):
            t = data[off:off + size]
            if t[:4] != b"TIM2":
                print(f"{f.name}.{i}: not TIM2 {t[:8]!r}")
                continue
            decode(t).save(out / f"{f.stem}.{i:03d}.png")
        print(f.name, len(parts(data)))


if __name__ == "__main__":
    main(sys.argv[1:])
