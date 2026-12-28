"""Read the two-volume disc (docs/re/disc.md): ISO9660 files, AFS archives, LZSS.

  python -X utf8 tools/disc.py x OUTDIR SN SYS ...   unpack those AFS (both layers) to OUTDIR/<name>/, LZSS entries unpacked
  python -X utf8 tools/disc.py ls                    list the files of both volumes"""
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
