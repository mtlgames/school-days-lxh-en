"""Decode every still of BG.AFS/BG2.AFS to work/gfx/bg/*.png (graphics survey): python -X utf8 tools/bgdump.py"""
import sys
from multiprocessing import Pool
from pathlib import Path

sys.path.append(str(Path(__file__).parent))
import disc  # noqa: E402
import tim2  # noqa: E402

OUT = disc.ISO.parents[1] / "work/gfx/bg"


def one(job):
    name, pos, size = job
    with open(disc.ISO, "rb") as f:
        f.seek(pos)
        data = disc.unlzss(f.read(size))
    pics = tim2.parts(data)
    done = 0
    for i, (off, n) in enumerate(pics):
        if data[off:off + 4] != b"TIM2":  # a few containers hold one non-picture record
            continue
        stem = Path(name).stem + (f".{i}" if len(pics) > 1 else "")
        tim2.decode(data[off:off + n]).convert("RGB").save(OUT / f"{stem}.png")
        done += 1
    return done


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = {}
    with open(disc.ISO, "rb") as f:
        fs = disc.files(f)
        for arc in ("BG", "BG2"):
            lba = fs[arc + ".AFS"][0]
            for name, off, size in disc.afs(f, lba):
                jobs.setdefault(name, (name, lba * 2048 + off, size))
    with Pool() as pool:
        total = sum(pool.map(one, jobs.values(), chunksize=16))
    print(len(jobs), "names,", total, "pictures")
