"""Build the disc from the dump: every archive is written again from its entries, everything else is copied.

  python -X utf8 tools/build.py              build/schooldays_en.iso: the English of script/ (docs: script_text.py),
                                             the redrawn stills (gfx_insert.py) and movies (movie.py)
  python -X utf8 tools/build.py --identity   no edits, all scripts unpacked and repacked: must come out byte-identical

A file that grows past its place moves to the zeroed tail of its volume (docs/re/disc.md); the others never move."""
import hashlib
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import check_rom  # noqa: E402
import disc  # noqa: E402
import engine  # noqa: E402
import font  # noqa: E402
import lzss  # noqa: E402
import script_text  # noqa: E402

END = 3347343  # the image's last sector, a UDF anchor


def plan(fs, sizes):
    """{path: (LBA, size)} for files of new sizes: in place, slid forward into a downstream shrunk file's slack
    (keeping every file near its original LBA for compact xdelta patches), or in the tail of its volume."""
    order = sorted(fs.items(), key=lambda kv: kv[1])
    tail, out = {}, {}
    for base, end in ((0, disc.LAYER1), (disc.LAYER1, END)):
        vol = [(p, lba, size) for p, (lba, size) in order if base <= lba < end]
        last_p, last_lba, last_size = vol[-1]
        last_new = max(last_size, sizes.get(last_p, last_size))
        tail[end] = last_lba + (last_new + disc.pad(last_new)) // 2048
        # Forward pass: if a root AFS grows slightly and a nearby downstream AFS shrank enough to absorb it,
        # slide the intervening AFS files forward by those few sectors instead of moving the grown file to the tail.
        placed, i = {}, 0
        while i < len(vol):
            p, lba, size = vol[i]
            new = sizes.get(p, size)
            sec = (new + disc.pad(new)) // 2048
            nxt = vol[i + 1][1] if i + 1 < len(vol) else end
            if lba + sec <= nxt:
                placed[p] = (lba, new)
                if lba + sec > tail[end]:
                    tail[end] = lba + sec
                i += 1
                continue
            # Try sliding vol[i..j] forward until the excess is absorbed by a shrunk downstream file
            cur, slide, ok = lba, [], False
            for j in range(i, len(vol)):
                pj, lbaj, sizej = vol[j]
                if "/" in pj or not pj.endswith(".AFS"):
                    break
                newj = sizes.get(pj, sizej)
                secj = (newj + disc.pad(newj)) // 2048
                start = max(lbaj, cur)
                slide.append((pj, start, newj))
                cur = start + secj
                nxtj = vol[j + 1][1] if j + 1 < len(vol) else end
                if cur <= nxtj:
                    ok = True
                    break
            if ok:
                for pj, start, newj in slide:
                    placed[pj] = (start, newj)
                if cur > tail[end]:
                    tail[end] = cur
                i += len(slide)
            else:
                placed[p] = (tail[end], new)
                tail[end] += sec
                i += 1
        out.update(placed)
    for end, used in tail.items():
        if used > end:
            sys.exit(f"build: the volume that ends at sector {end} is {used - end} sectors too full")
    return out


def build(out, edits):
    """Write the image. edits: {"SN.AFS": {entry index: bytes}, "SLPM_670.15": bytes, ...}. Returns its SHA-1."""
    unknown = set(edits)
    with open(disc.ISO, "rb") as f, open(out, "w+b") as g:
        fs = disc.files(f)
        assert unknown <= set(fs), unknown - set(fs)
        content = {}
        for path, (lba, _) in fs.items():
            if path.endswith(".AFS"):
                content[path] = disc.pack_afs(f, lba, edits.get(path, {}))
            elif path in edits:
                content[path] = len(edits[path]), [edits[path]]
        new = plan(fs, {path: size for path, (size, _) in content.items()})

        def copy(start, end):
            for lba in range(start, end, disc.CHUNK // 2048):
                g.write(disc.read(f, lba, min(disc.CHUNK, (end - lba) * 2048)))

        at = 0
        for path, (lba, size) in sorted(new.items(), key=lambda kv: kv[1]):
            if path not in content:
                continue
            assert lba >= at, f"{path}: planned LBA {lba} overlaps previous end {at}"
            if lba > at:
                copy(at, lba)
            g.writelines(content[path][1])
            g.write(bytes(disc.pad(g.tell())))
            at = g.tell() // 2048
        copy(at, END + 1)
        for path in content:
            if new[path] == fs[path]:
                continue
            if "/" not in path:
                disc.set_extent(g, path, fs[path], new[path])
            else:
                assert new[path] == fs[path], f"{path}: only files in the root can change size"
        g.seek(0)
        return hashlib.file_digest(g, "sha1").hexdigest()


def repack(raw):
    return lzss.pack(disc.unlzss(raw))


def repacked_scripts():
    """Edits that change nothing: every script and the system pictures through the unpacker and the packer."""
    edits = {}
    with open(disc.ISO, "rb") as f, Pool() as pool:
        fs = disc.files(f)
        for path in ("SN.AFS", "SN2.AFS", "SYS.AFS"):
            lba = fs[path][0]
            entries = [(i, disc.read(f, lba, size, off)) for i, (name, off, size) in enumerate(disc.afs(f, lba))
                       if name.lower().endswith(disc.PACKED)]
            edits[path] = dict(zip([i for i, _ in entries], pool.map(repack, [raw for _, raw in entries], 4)))
    return edits


def translate(prefix, raw, text, names):
    x = disc.unlzss(raw)
    new = script_text.apply(prefix, x, text, names)
    return lzss.pack(new) if new != x else None


def english(docs=None):
    """Edits with the English of script/ (or docs, in its form): the scripts it changes, the ELF and the font."""
    text, names = script_text.english(docs or script_text.load())
    edits, jobs = {path: {} for path in script_text.LAYERS.values()}, []
    mine = {}
    for ident, t in text.items():
        mine.setdefault("_".join(ident.split("_")[:2]), {})[ident] = t
    scripts = script_text.originals()
    for layer, index, _, raw in scripts:
        prefix = f"s{layer}_{index - 1}"
        jobs.append((prefix, raw, mine.get(prefix, {}), names))
    with Pool() as pool:
        for (layer, index, _, _), new in zip(scripts, pool.starmap(translate, jobs, 16)):
            if new:
                edits[script_text.LAYERS[layer]][index] = new
    print(", ".join(f"{path}: {len(e)} scripts changed" for path, e in edits.items()))
    program = script_text.apply_elf(script_text.original_elf(), text)
    return edits | {engine.ELF: engine.patch_elf(program), engine.FONT: font.patch(engine.original(engine.FONT))}


def main(argv):
    if argv not in ([], ["--identity"]):
        sys.exit(__doc__)
    check_rom.check()
    out = ROOT / ("build/identity.iso" if argv else "build/schooldays_en.iso")
    out.parent.mkdir(exist_ok=True)
    if not argv:
        import gfx_insert
        import movie
        print(f"{out.name}: SHA-1 {build(out, english() | gfx_insert.edits() | movie.edits())}")
        return 0
    got = build(out, repacked_scripts())
    same = got in (ROOT / "rom.sha1").read_text(encoding="utf-8").lower().split()
    print(f"{out.name}: SHA-1 {got}, " + ("identical to the dump" if same else "NOT the dump's (rom.sha1); image kept"))
    if same:
        out.unlink()
    return not same


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
