"""Read the two-volume disc (docs/re/disc.md): ISO9660 files, AFS archives, LZSS; the AFS and directory writers
that build.py uses. The LZSS packer is lzss.py.

  python -X utf8 tools/disc.py x OUTDIR SN SYS ...   unpack those AFS (both layers) to OUTDIR/<name>/, LZSS entries unpacked
  python -X utf8 tools/disc.py ls                    list the files of both volumes"""
import binascii
import struct
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))
from skill import SKILL  # noqa: E402

sys.path.append(str(Path(SKILL) / "scripts"))
import iso9660  # noqa: E402

ISO = Path(__file__).resolve().parents[1] / "rom/School Days LxH (Japan).iso"
LAYER1 = 1444816  # sector where the second volume starts; its LBAs are relative to it
PACKED = (".zpk", ".spc")
CHUNK = 1 << 22


class _Vol:
    def __init__(self, f, base):
        self.f, self.base = f, base * 2048

    def seek(self, pos):
        self.f.seek(self.base + pos)

    def read(self, n):
        return self.f.read(n)


def files(f):
    """{path: (absolute LBA, size)} of both volumes. Paths have no leading slash."""
    out = {}
    for base in (0, LAYER1):
        for p, lba, size, _ in iso9660.listing(_Vol(f, base)):
            out.setdefault(p.lstrip("/"), (base + lba, size))
    return out


def read(f, lba, size, off=0):
    f.seek(lba * 2048 + off)
    return f.read(size)


def afs(f, lba):
    """[(name, offset in the archive, size)] of the AFS starting at sector lba."""
    head = read(f, lba, 8)
    assert head[:4] == b"AFS\0", head
    n = struct.unpack_from("<I", head, 4)[0]
    table = struct.unpack(f"<{n * 2 + 2}I", read(f, lba, n * 8 + 8, 8))
    names = read(f, lba, table[-1], table[-2])
    return [(names[i * 48:i * 48 + 32].split(b"\0")[0].decode("cp932"), table[i * 2], table[i * 2 + 1])
            for i in range(n)]


def pad(n):
    return -n % 2048


def pack_afs(f, lba, edits):
    """(size, chunks) of the AFS at lba, written again with edits {entry index: bytes} in place of those entries."""
    entries = afs(f, lba)
    sizes = [len(edits[i]) if i in edits else size for i, (_, _, size) in enumerate(entries)]
    n = len(entries)
    pos = n * 8 + 16
    pos += pad(pos)
    first, table = pos, []
    for size in sizes:
        table += pos, size
        pos += size + pad(size)
    head = struct.pack(f"<I{n * 2 + 2}I", n, *table, pos, n * 48)
    old = struct.unpack("<II", read(f, lba, 8, 8 + n * 8))
    names = bytearray(read(f, lba, old[1], old[0]))
    for i in range(n):  # the packer's quirk: each name entry ends with the i-th word of the header, not its size
        names[i * 48 + 44:i * 48 + 48] = head[i * 4:i * 4 + 4]

    def chunks():
        yield (b"AFS\0" + head).ljust(first, b"\0")
        for i, (_, off, size) in enumerate(entries):
            if i in edits:
                yield edits[i]
            else:
                for o in range(0, size, CHUNK):
                    yield read(f, lba, min(CHUNK, size - o), off + o)
            yield bytes(pad(sizes[i]))
        yield bytes(names) + bytes(pad(len(names)))
    return pos + len(names) + pad(len(names)), chunks()


def set_extent(g, path, old, new):
    """Point the ISO9660 record and the UDF file entry of a file at the root of g (r+b) from old to new (LBA, size)."""
    base = LAYER1 if old[0] >= LAYER1 else 0
    (was, was_size), (lba, size) = ((e[0] - base, e[1]) for e in (old, new))
    root, = struct.unpack("<I", read(g, base + 16, 4, 156 + 2))
    name = path.encode() + b";1"
    sector = bytearray(read(g, base + root, 2048))
    rec = sector.index(bytes([len(name)]) + name) - 32
    assert struct.unpack_from("<I4xI", sector, rec + 2) == (was, was_size), path
    for at, value in ((2, lba), (10, size)):
        struct.pack_into("<I", sector, rec + at, value)
        struct.pack_into(">I", sector, rec + at + 4, value)
    _write(g, base + root, sector)

    start, = struct.unpack("<I", read(g, base + 34, 4, 188))  # of the UDF partition; its block numbers count from here
    for at in range(start, start + 100):
        fe = bytearray(read(g, base + at, 2048))
        ads = 176 + struct.unpack_from("<I", fe, 168)[0]
        if fe[:2] == b"\x05\x01" and struct.unpack_from("<II", fe, ads) == (was_size, was - start):
            break
    else:
        raise ValueError(f"{path}: no UDF file entry")
    struct.pack_into("<QQ", fe, 56, size, (size + pad(size)) // 2048)
    struct.pack_into("<II", fe, ads, size, lba - start)
    crc_len, = struct.unpack_from("<H", fe, 10)
    struct.pack_into("<H", fe, 8, binascii.crc_hqx(fe[16:16 + crc_len], 0))
    fe[4] = sum(fe[:4] + fe[5:16]) & 0xFF
    _write(g, base + at, fe)


def _write(g, lba, data):
    g.seek(lba * 2048)
    g.write(data)


def unlzss(data):
    size = struct.unpack_from("<I", data)[0]
    ring, r, out, i, flags = bytearray(4096), 0xFEE, bytearray(), 4, 0
    while len(out) < size:
        flags >>= 1
        if not flags & 0x100:
            flags = data[i] | 0xFF00
            i += 1
        if flags & 1:
            chunk = data[i:i + 1]
            i += 1
            out += chunk
            ring[r] = chunk[0]
            r = (r + 1) & 0xFFF
        else:
            a, b = data[i], data[i + 1]
            i += 2
            pos = a | (b & 0xF0) << 4
            for k in range((b & 0x0F) + 3):
                c = ring[(pos + k) & 0xFFF]
                out.append(c)
                ring[r] = c
                r = (r + 1) & 0xFFF
    return bytes(out[:size])


def main(argv):
    with open(ISO, "rb") as f:
        fs = files(f)
        if argv[:1] == ["ls"]:
            for p, (lba, size) in sorted(fs.items(), key=lambda kv: kv[1]):
                print(f"{lba:8d} {size:11d} {p}")
        elif argv[:1] == ["x"] and len(argv) > 2:
            out = Path(argv[1])
            for name in argv[2:]:
                lba, _ = fs[f"{name}.AFS"]
                dest = out / name
                dest.mkdir(parents=True, exist_ok=True)
                entries = afs(f, lba)
                for entry, off, size in entries:
                    data = read(f, lba, size, off)
                    if entry.lower().endswith(PACKED):
                        data = unlzss(data)
                    (dest / entry).write_bytes(data)
                print(f"{name}: {len(entries)} entries, {len({e for e, _, _ in entries})} names")
        else:
            sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
