"""The redrawn textures as build edits: {"BG.AFS": {entry: bytes}, ..., "SV.BIN": bytes}.

  python -X utf8 tools/gfx_insert.py     packs them and prints what BG.AFS/BG2.AFS gain or lose (they cannot grow)

Packed entries are cached in work/cache/gfx by the hash of the original entry and the new pixels."""
import hashlib
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image

import disc
import gfx
import gfx_cards
import gfx_early
import gfx_festival
import gfx_late
import tim2

CACHE = disc.ISO.parents[1] / "work/cache/gfx"


def render():
    """{name: image} of every redrawn texture; names are sys/..., sv/... or bg/stem[.part]."""
    images = gfx.render("system")
    for module in (gfx_cards, gfx_early, gfx_festival, gfx_late):
        images |= module.render()
    return images


def merge(name, original, redrawn):
    """The redrawn RGB over the original alpha. Episode number cards use alpha as the lettering's mask, so
    inside the number's box gfx_cards draws the alpha too."""
    after = np.array(redrawn.convert("RGBA"))
    alpha = np.array(original.convert("RGBA"))[:, :, 3]
    if "sub_title" in name.lower():
        x0, y0, x1, y1 = gfx_cards.NUMBER
        alpha[y0:y1, x0:x1] = after[y0:y1, x0:x1, 3]
    after[:, :, 3] = alpha
    return Image.fromarray(after)


def pack(job):
    """One BG entry with its redrawn pictures. job: (stem, raw entry, {part: redrawn image})."""
    stem, raw, images = job
    key = hashlib.sha1(raw + b"".join(bytes([i]) + im.convert("RGBA").tobytes() for i, im in sorted(images.items())))
    cached = CACHE / (key.hexdigest() + ".spc")
    if cached.exists():
        return cached.read_bytes()
    data = disc.unlzss(raw)
    parts = tim2.parts(data)
    merged = {i: merge(stem, tim2.decode(data[parts[i][0]:sum(parts[i])]), im) for i, im in images.items()}
    out = gfx.repack(raw, merged)
    cached.write_bytes(out)
    return out


def bg_edits(images):
    """{"BG.AFS": {index: bytes}, "BG2.AFS": {...}} and each archive's growth in bytes."""
    stems = {}
    for name, im in images.items():
        if name.startswith("bg/"):
            stem, _, part = name[3:].partition(".")
            stems.setdefault(stem, {})[int(part or 0)] = im
    CACHE.mkdir(parents=True, exist_ok=True)
    edits, growth, found = {}, {}, set()
    with disc.ISO.open("rb") as f, Pool() as pool:
        fs = disc.files(f)
        for arc in ("BG.AFS", "BG2.AFS"):
            lba = fs[arc][0]
            hits = [(i, Path(n).stem, off, size) for i, (n, off, size) in enumerate(disc.afs(f, lba))
                    if Path(n).stem in stems]
            jobs = [(stem, disc.read(f, lba, size, off), stems[stem]) for _, stem, off, size in hits]
            packed = pool.map(pack, jobs, chunksize=4)
            edits[arc] = {i: new for (i, *_), new in zip(hits, packed)}
            growth[arc] = sum(len(new) + disc.pad(len(new)) - size - disc.pad(size)
                              for (*_, size), new in zip(hits, packed))
            found |= {stem for _, stem, _, _ in hits}
    assert found == set(stems), f"not on the disc: {sorted(set(stems) - found)}"
    return edits, growth


def edits():
    images = render()
    bg, growth = bg_edits(images)
    over = {a: g for a, g in growth.items() if g > 0}
    if over:
        sys.exit(f"build: redrawn pictures make {over} bytes more than BG/BG2 hold")
    return gfx.system_edits(images) | bg


if __name__ == "__main__":
    found = bg_edits(render())[1]
    print(found)
