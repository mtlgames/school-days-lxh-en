"""Render translated TIM2 labels from gfx/GROUP.tsv into gfx/out/GROUP. Use --pilot for a test disc.

    python -X utf8 tools/gfx.py system
    python -X utf8 tools/gfx.py system --pilot

Rows: image (relative to work/gfx, no .png), x y w h, paper and ink (hex RGB), em size and text.
Paper may be 'inpaint' for lettering over artwork, or '-' for a transparent overprint.
"""
import argparse
from collections import defaultdict
from pathlib import Path
import struct

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import disc
import font
import lzss
import tim2

ROOT = Path(__file__).resolve().parents[1]
GFX = ROOT / "gfx"
ORIG = ROOT / "work/gfx"


def label(im, rect, paper, ink, size, text, stroke=None):
    x, y, w, h = rect
    if not (0 <= x < x+w <= im.width and 0 <= y < y+h <= im.height):
        raise ValueError((text, rect, im.size))
    if paper == "inpaint":
        import cv2
        mask = np.zeros((im.height, im.width), dtype=np.uint8)
        mask[y:y+h, x:x+w] = 255
        im.paste(Image.fromarray(cv2.inpaint(np.asarray(im.convert("RGB")), mask, 3, cv2.INPAINT_TELEA)),
                 (0, 0), Image.fromarray(mask))
    elif paper != "-":
        im.paste("#" + paper, (x, y, x+w, y+h))
    if text == "-":
        return
    face = ImageFont.truetype(font.TTF, size)
    if stroke is None:
        stroke = 1 if paper == "inpaint" else 0
    l, t, r, b = face.getbbox(text, stroke_width=stroke)
    glyph = Image.new("RGBA", (r-l, b-t))
    pen = ImageDraw.Draw(glyph)
    if size <= 11:
        pen.fontmode = "1"
    pen.text((-l, -t), text, font=face, fill="#" + ink, stroke_width=stroke, stroke_fill="black")
    if glyph.height > h or glyph.width > w * 1.45:
        raise ValueError(f"{text}: {glyph.size} won't fit {w}x{h}")
    if glyph.width > w:
        glyph = glyph.resize((w, glyph.height), Image.Resampling.LANCZOS)
    im.alpha_composite(glyph, (x+(w-glyph.width)//2, y+(h-glyph.height)//2))


def render(group):
    rows = (GFX / f"{group}.tsv").read_text(encoding="utf-8").splitlines()
    images = {}
    for row in rows[1:]:
        if not row or row.startswith("#"):
            continue
        name, x, y, w, h, paper, ink, size, text = row.split("\t")
        if name not in images:
            images[name] = Image.open(ORIG / f"{name}.png").convert("RGBA")
        label(images[name], tuple(map(int, (x, y, w, h))), paper, ink, int(size), text)
    for name, im in images.items():
        target = GFX / "out" / group / f"{name}.png"
        target.parent.mkdir(parents=True, exist_ok=True)
        im.save(target)
    print(group, len(images), "textures")
    return images


def patch(t, translated):
    """Keep palette, header, alpha convention and all unchanged texel bytes."""
    base = 16 if t[5] == 0 else 128
    _, _, length, head, colors, _, _, clut, typ, w, h = struct.unpack_from("<IIIHHBBBBHH", t, base)
    start = base + head
    before = np.asarray(tim2.decode(t))
    after = np.asarray(translated.convert("RGBA"))
    assert before.shape == after.shape
    changed = (before != after).any(axis=2)
    result = bytearray(t)
    if typ == 3:
        pixels = np.frombuffer(result, np.uint8, w*h*4, start).reshape(h, w, 4)
        pixels[changed] = after[changed]
        pixels[:, :, 3][changed] = (after[:, :, 3][changed].astype(int)+1)//2
    else:
        assert typ == 5 and clut & 63 == 3 and colors == 256
        pal = np.frombuffer(t, np.uint8, 1024, start+length).reshape(256, 4).astype(np.int32)
        pal[:, 3] = np.minimum(pal[:, 3] * 2, 255)
        if not clut & 128:
            pal = pal.reshape(8, 4, 8, 4)[:, [0, 2, 1, 3]].reshape(256, 4)
        pixels = np.frombuffer(result, np.uint8, w*h, start).reshape(h, w)
        unique, inverse = np.unique(after[changed], axis=0, return_inverse=True)
        best = [np.argmin(((pal - color)**2).sum(axis=1)) for color in unique]
        pixels[changed] = np.asarray(best, dtype=np.uint8)[inverse.flatten()]
    return bytes(result)


def repack(raw, images, lazy=False):
    data = bytearray(disc.unlzss(raw))
    parts = tim2.parts(data)
    for index, im in images.items():
        off, size = parts[index]
        data[off:off+size] = patch(data[off:off+size], im)
    return lzss.pack_lazy(bytes(data)) if lazy else lzss.pack(data)


def system_edits(images):
    sysfiles, save = defaultdict(dict), {}
    for name, im in images.items():
        folder, item = name.split("/")
        if folder == "sys":
            stem, index = item.rsplit(".", 1)
            sysfiles[stem + ".spc"][int(index)] = im
        elif folder == "sv":
            save[int(item)] = im
    with disc.ISO.open("rb") as f:
        fs = disc.files(f)
        lba = fs["SYS.AFS"][0]
        edits = {i: repack(disc.read(f, lba, n, off), sysfiles[name], lazy=True)
                 for i, (name, off, n) in enumerate(disc.afs(f, lba)) if name in sysfiles}
        assert len(edits) == len(sysfiles)
        return {"SYS.AFS": edits, "SYS2.AFS": edits, "SV.BIN": repack(disc.read(f, *fs["SV.BIN"]), save)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("group")
    ap.add_argument("--pilot", action="store_true")
    args = ap.parse_args()
    rendered = render(args.group)
    if args.pilot:
        import build
        assert args.group == "system"
        build.check_rom.check()
        print(build.build(ROOT / "build/system.iso", build.english() | system_edits(rendered)))
