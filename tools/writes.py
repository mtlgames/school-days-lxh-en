"""The build writes only what it should: every other file and archive entry is the dump's, byte for byte.

  python -X utf8 tools/writes.py [build/schooldays_en.iso]

Scripts may change in SN/SN2, the redrawn stills in BG/BG2 (all of them must), and in MV/MV2 the lettered movies,
only inside their video packets (payload and times) and at their old size. In SYS/SYS2 (two containers) and SV.BIN
only the redrawn TIM2 pictures change; in the ELF only src/text.asm's hooks and cave, the text ranges, the free
space and the pointers to text; in the font only the bits of the letters' glyphs."""
import sys
from pathlib import Path

import disc
import elf
import engine
import font
import gfx_insert
import movie
import tim2

ROOT = Path(__file__).resolve().parents[1]
WHOLE = {"SLPM_670.15", "GAKU_M.FNT", "SV.BIN"}  # checked by their own rules below


def program(old, new):
    """Problems with the built ELF."""
    if len(old) != len(new):
        return [f"{engine.ELF}: size changed"]
    code = engine.patch_elf(old)
    hooks = {i for i in range(len(old)) if code[i] != old[i]}
    allowed = set(hooks)

    def allow(address, n):
        allowed.update(range(address - elf.BASE, address - elf.BASE + n))

    for lo, hi, _ in elf.TEXT:
        allow(lo, hi - lo)
    allow(elf.FREE[0], elf.FREE[1] - elf.FREE[0])
    refs = elf.references(old)
    for address, *_ in elf.strings(old):
        for kind, at in refs.get(address, ()):
            if kind == "ptr":
                allow(at, 4)
    for at in elf.SPEAKER_REFS.values():
        allow(at, 2)
    outside = [i for i in range(len(old)) if old[i] != new[i] and i not in allowed]
    lost = [i for i in hooks if new[i] != code[i]]
    return [f"{engine.ELF}: {len(x)} bytes {why}, first at {x[0] + elf.BASE:x}"
            for x, why in ((outside, "written outside the allowed ranges"), (sorted(lost), "of the patch lost")) if x]


def letters(old, new):
    """Problems with the built font: only the bits of our one-byte glyphs may differ."""
    if len(old) != len(new):
        return [f"{engine.FONT}: size changed"]
    mask = bytearray(len(old))
    for byte in font.glyphs():
        g = font.index(byte)
        for i in range(font.CELL * font.CELL):
            mask[g // 2 * 288 + i // 2] |= 3 << (4 * (i & 1) + 2 * (g & 1))
    wrong = sum(bool((a ^ b) & ~m) for a, b, m in zip(old, new, mask))
    return [f"{engine.FONT}: {wrong} bytes changed outside the letters' glyphs"] if wrong else []


def pictures(where, old, new, wanted):
    """Problems with a packed TIM2 container: exactly the wanted parts may (and must) differ."""
    a, b = disc.unlzss(old), disc.unlzss(new)
    parts = tim2.parts(a)
    if len(a) != len(b) or tim2.parts(b) != parts:
        return [f"{where}: layout changed"]
    changed = {i for i, (o, n) in enumerate(parts) if a[o:o + n] != b[o:o + n]}
    x, y = bytearray(a), bytearray(b)
    for o, n in (parts[i] for i in wanted):
        x[o:o + n] = y[o:o + n] = bytes(n)
    if changed == wanted and x == y:
        return []
    return [f"{where}: pictures {sorted(changed)} changed, expected {sorted(wanted)}; or bytes outside them"]


def same(a, b, x, y, size):
    """Whether size bytes at sector x of a (from byte off) and at sector y of b are equal."""
    return all(disc.read(a, x[0], min(disc.CHUNK, size - o), x[1] + o) ==
               disc.read(b, y[0], min(disc.CHUNK, size - o), y[1] + o) for o in range(0, size, disc.CHUNK))


def check(iso):
    names = gfx_insert.render()
    stems = {name[3:].partition(".")[0] for name in names if name.startswith("bg/")}
    system, save = {}, {int(name.split("/")[1]) for name in names if name.startswith("sv/")}
    for name in names:
        if name.startswith("sys/"):
            stem, part = name[4:].rsplit(".", 1)
            system.setdefault(stem + ".spc", set()).add(int(part))
    films = {"MV.AFS": set(), "MV2.AFS": set()}
    for arc, index, *_ in movie.movies():
        films[arc].add(index)
    bad, expected, changed_stems, changed_films = [], set(), set(), {a: set() for a in films}
    with disc.ISO.open("rb") as a, open(iso, "rb") as b:
        old, new = disc.files(a), disc.files(b)
        assert set(old) == set(new), set(old) ^ set(new)
        for path, (lba, size) in sorted(old.items()):
            at, length = new[path]
            if path in WHOLE:
                was, now = disc.read(a, lba, size), disc.read(b, at, length)
                if path == engine.ELF:
                    bad += program(was, now)
                elif path == engine.FONT:
                    bad += letters(was, now)
                else:
                    bad += pictures(path, was, now, save)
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
                if path in ("BG.AFS", "BG2.AFS") and Path(name).stem in stems:
                    expected.add((path, Path(name).stem))
                if n == n2 and same(a, b, (lba, off), (at, off2), n):
                    continue
                if path in ("SN.AFS", "SN2.AFS") and name.endswith(".zpk"):
                    continue
                if path in ("SYS.AFS", "SYS2.AFS") and name in system:
                    bad += pictures(f"{path} {name}", disc.read(a, lba, n, off), disc.read(b, at, n2, off2),
                                    system[name])
                    continue
                if path in ("BG.AFS", "BG2.AFS") and Path(name).stem in stems:
                    changed_stems.add((path, Path(name).stem))
                    continue
                if path in films and i in films[path] and n == n2:
                    x, y = bytearray(disc.read(a, lba, n, off)), bytearray(disc.read(b, at, n, off2))
                    slots = movie.video_slots(x)
                    # packets keep their place and payload length; their stamps and their video may differ
                    moved = [s[:2] for s in slots] != [s[:2] for s in movie.video_slots(y)]
                    for o, length, stamp in slots:
                        x[o:o + length] = y[o:o + length] = bytes(length)
                        if stamp:  # the header after the packet's length: stuffing, STD buffer size, stamp
                            h = x.rfind(b"\0\0\1\xe0", 0, stamp[0]) + 6
                            x[h:o] = y[h:o] = bytes(o - h)
                    if x == y and not moved:
                        changed_films[path].add(i)
                        continue
                bad.append(f"{path} {i} {name}")
    bad += [f"still not in the build: {a} {s}" for a, s in sorted(expected - changed_stems)]
    bad += [f"still in neither BG: {s}" for s in sorted(stems - {s for _, s in expected})]
    bad += [f"movie not in the build: {a} {i}" for a in films for i in sorted(films[a] - changed_films[a])]
    for line in bad[:40]:
        print(line)
    print(f"{len(changed_stems)} stills, {sum(map(len, changed_films.values()))} movies changed; {len(bad)} problems")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(check(sys.argv[1] if len(sys.argv) > 1 else ROOT / "build/schooldays_en.iso"))
