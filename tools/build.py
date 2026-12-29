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
    """{path: (LBA, size)} for files of new sizes: in place, or in the tail of their volume."""
    order = sorted(fs.items(), key=lambda kv: kv[1])
    tail, out = {}, {}
    for base, end in ((0, disc.LAYER1), (disc.LAYER1, END)):
        lba, size = max(e for e in fs.values() if base <= e[0] < end)
        tail[end] = lba + (size + disc.pad(size)) // 2048
    for i, (path, (lba, size)) in reversed(list(enumerate(order))):  # the last file first: it may grow into the tail
        end = disc.LAYER1 if lba < disc.LAYER1 else END
        room = (order[i + 1][1][0] if i + 1 < len(order) and order[i + 1][1][0] < end else end) - lba
        new = sizes.get(path, size)
        sectors = (new + disc.pad(new)) // 2048
        if sectors > room:
            lba, tail[end] = tail[end], tail[end] + sectors
        elif lba + sectors > tail[end]:  # the volume's last file grew in place
            tail[end] = lba + sectors
        out[path] = lba, new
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
        for path, (lba, _) in sorted(fs.items(), key=lambda kv: kv[1]):
            if path in content and new[path][0] == lba:
                copy(at, lba)
                g.writelines(content[path][1])
                g.write(bytes(disc.pad(g.tell())))
                at = g.tell() // 2048
        copy(at, END + 1)
        for path in content:
            if new[path][0] != fs[path][0]:
                g.seek(new[path][0] * 2048)
                g.writelines(content[path][1])
                g.write(bytes(disc.pad(g.tell())))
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
