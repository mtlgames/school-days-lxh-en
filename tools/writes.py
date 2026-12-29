"""The build writes only what it should: every other file and archive entry is the dump's, byte for byte.

  python -X utf8 tools/writes.py [build/schooldays_en.iso]

Scripts may change in SN/SN2, two containers in SYS/SYS2, the redrawn stills in BG/BG2 (all of them must), and
in MV/MV2 the lettered movies, only inside their video packets (payload and times) and at their old size."""
import sys
from pathlib import Path

import disc
import gfx_insert
import movie

ROOT = Path(__file__).resolve().parents[1]
WHOLE = {"SLPM_670.15", "GAKU_M.FNT", "SV.BIN"}


def same(a, b, x, y, size):
    """Whether size bytes at sector x of a (from byte off) and at sector y of b are equal."""
    return all(disc.read(a, x[0], min(disc.CHUNK, size - o), x[1] + o) ==
               disc.read(b, y[0], min(disc.CHUNK, size - o), y[1] + o) for o in range(0, size, disc.CHUNK))


def check(iso):
    stems = {name[3:].partition(".")[0] for name in gfx_insert.render() if name.startswith("bg/")}
    films = {"MV.AFS": set(), "MV2.AFS": set()}
    for arc, index, *_ in movie.movies():
        films[arc].add(index)
    bad, changed_stems, changed_films = [], set(), {a: set() for a in films}
    with disc.ISO.open("rb") as a, open(iso, "rb") as b:
        old, new = disc.files(a), disc.files(b)
        assert set(old) == set(new), set(old) ^ set(new)
        for path, (lba, size) in sorted(old.items()):
            at, length = new[path]
            if path in WHOLE:
                continue
            if not path.endswith(".AFS"):
                if length != size or not same(a, b, (lba, 0), (at, 0), size):
                    bad.append(path)
                continue
            was, now = disc.afs(a, lba), disc.afs(b, at)
            if [n for n, *_ in was] != [n for n, *_ in now]:
                bad.append(f"{path}: other entries")
                continue
            for i, ((name, off, n), (_, off2, n2)) in enumerate(zip(was, now)):
                if n == n2 and same(a, b, (lba, off), (at, off2), n):
                    continue
                if path in ("SN.AFS", "SN2.AFS") and name.endswith(".zpk"):
                    continue
                if path in ("SYS.AFS", "SYS2.AFS") and name in ("logo.spc", "title.spc"):
                    continue
                if path in ("BG.AFS", "BG2.AFS") and Path(name).stem in stems:
                    changed_stems.add(Path(name).stem)
                    continue
                if path in films and i in films[path] and n == n2:
                    x, y = bytearray(disc.read(a, lba, n, off)), bytearray(disc.read(b, at, n, off2))
                    for o, length, stamp in movie.video_slots(x):
                        x[o:o + length] = y[o:o + length] = bytes(length)
                        if stamp:
                            x[stamp[0]:sum(stamp)] = y[stamp[0]:sum(stamp)] = bytes(stamp[1])
                    if x == y:
                        changed_films[path].add(i)
                        continue
                bad.append(f"{path} {i} {name}")
    bad += [f"still not in the build: {s}" for s in sorted(stems - changed_stems)]
    bad += [f"movie not in the build: {a} {i}" for a in films for i in sorted(films[a] - changed_films[a])]
    for line in bad[:40]:
        print(line)
    print(f"{len(changed_stems)} stills, {sum(map(len, changed_films.values()))} movies changed; {len(bad)} problems")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(check(sys.argv[1] if len(sys.argv) > 1 else ROOT / "build/schooldays_en.iso"))
