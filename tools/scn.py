"""Parse the script bytecode of SN*.AFS (docs/re/script.md).

  python -X utf8 tools/scn.py check DIR...        parse every *.zpk, check jump targets
  python -X utf8 tools/scn.py dump FILE           one line per instruction

A file is: u32 offsets (the label table; the first one is where code starts), then instructions.
Operand kinds: w = 2 bytes (value, or a variable reference when the high byte is 0x80), j = u32 jump target
(offset in this file), s = NUL-terminated Shift-JIS, b = 1 byte. Opcode handlers: ELF table at 0x206ec8."""
import bisect
import collections
import struct
import sys
from pathlib import Path

# '}' block: entry type -> number of strings (start, end, [speaker,] text...)
ENTRY = {1: 5, 2: 3, 3: 6, 4: 4, 5: 3}

FIXED = {
    0x00: "", 0x01: "j", 0x02: "ww", 0x03: "j", 0x04: "ww", 0x05: "", 0x06: "wwj", 0x07: "wwj", 0x08: "wwj",
    0x09: "wwj", 0x0A: "wwj", 0x0B: "wwj", 0x0C: "wj", 0x0D: "wj", 0x0F: "", 0x10: "ww", 0x11: "ww",
    0x12: "ww", 0x13: "ww", 0x14: "ww", 0x15: "ww", 0x16: "ww", 0x17: "ww", 0x18: "ww", 0x19: "wwww",
    0x1A: "ww", 0x1B: "", 0x1C: "", 0x1D: "www", 0x1E: "wwwww", 0x1F: "wwwwww", 0x20: "www", 0x21: "www",
    0x22: "ww", 0x23: "www", 0x24: "wbbbb", 0x25: "ww", 0x2D: "ww", 0x2E: "", 0x2F: "w", 0x30: "wwwww",
    0x33: "", 0x35: "ww", 0x36: "w", 0x37: "", 0x39: "ww", 0x3A: "j", 0x3C: "w", 0x3D: "", 0x41: "w",
    0x42: "wwww", 0x43: "w", 0x4A: "bb", 0x55: "s", 0x57: "", 0x59: "", 0x5A: "", 0x5D: "w", 0x5F: "",
    0x66: "", 0x69: "w", 0x6A: "", 0x6B: "bb", 0x6C: "wwww", 0x6D: "w", 0x6F: "www", 0x70: "", 0x72: "ww",
    0x73: "ww", 0x74: "w", 0x75: "ww", 0x76: "", 0x77: "", 0x78: "", 0x79: "w", 0x7A: "", 0x7B: "s",
    0x7C: "s", 0x7E: "", 0x34: "wwwww", 0x38: "w", 0x3B: "w", 0x4B: "ww", 0x4C: "www", 0x4D: "wwwww",
    0x4E: "ww", 0x4F: "www", 0x51: "wwwwww", 0x58: "w", 0x5B: "wwwww", 0x5C: "www", 0x68: "wwwww",
    0x6E: "ww", 0x71: "www",
}
# opcodes 0x80 and up share the handler of op & 0x7f, except these
OWN = {0x9A: "bbbb", 0x9B: "", 0x9C: "", 0xA5: "bbbb", 0xC3: "bb", 0xD9: "", 0xDA: "", 0xF8: "",
       0xFA: "", 0xFC: "s", 0xFE: ""}
# opcodes whose handler is the empty one
for _op in (0x26, 0x27, 0x28, 0x29, 0x2A, 0x2B, 0x2C, 0x3E, 0x3F, 0x40, 0x45, 0x46, 0x47, 0x48, 0x49, 0x50,
            0x52, 0x53, 0x56, 0x5E, 0x60, 0x61, 0x62, 0x63, 0x64, 0x65, 0x67):
    FIXED[_op] = ""


MAP_MAGIC = 0x5AFE  # no label has this high half: a script is at most 0x8080 bytes


class Unknown(Exception):
    pass


def read_w(x, p):
    return struct.unpack_from("<h", x, p)[0]


def instruction(x, p):
    """(end, [(kind, offset)]) of the instruction at p."""
    op, q, args = x[p], p + 1, []

    def take(kind):
        nonlocal q
        args.append((kind, q))
        if kind == "s":
            q = x.index(0, q) + 1
        else:
            q += {"w": 2, "j": 4, "b": 1}[kind]
        return args[-1][1]

    base = op if op in OWN or op in (0x7F, 0xFF) else op & 0x7F
    if base == 0x7D:
        while x[q]:
            kind = x[q]
            if kind not in ENTRY:
                raise Unknown(f"'}}' entry type {kind:02x} at {q:x}")
            take("b")
            for _ in range(ENTRY[kind]):
                take("s")
        q += 1
    elif base == 0x54:  # timed choice: ?, ?, count, time, then count x (?, text)
        take("w")
        take("w")
        count = read_w(x, take("w"))
        take("w")
        for _ in range(count):
            take("w")
            take("s")
    elif base in (0x31, 0x32):  # menu choice: count x (condition, ?, target, text)
        for _ in range(read_w(x, take("w"))):
            take("w")
            take("w")
            take("j")
            take("s")
    elif base == 0x0E:
        take("w")
        for _ in range(read_w(x, take("w"))):
            take("w")
            take("j")
    elif base == 0x44:
        take("w")
        if read_w(x, take("w")) == -1:
            take("b")
    else:
        sig = OWN.get(base, FIXED.get(base))
        if sig is None:
            raise Unknown(f"opcode {op:02x}")
        for kind in sig:
            take(kind)
    return q, args


def parse(x):
    """[(offset, opcode, args)], label table. Raises Unknown with the offset."""
    start = struct.unpack_from("<I", x)[0]
    table = savemap(x)
    labels = list(struct.unpack_from(f"<{start // 4 - (len(table) + 1 if table else 0)}I", x))
    p, out = start, []
    while p < len(x):
        try:
            end, args = instruction(x, p)
        except (Unknown, ValueError, IndexError, struct.error) as e:
            prev = " ".join(f"{o:02x}" for _, o, _ in out[-6:])
            raise Unknown(f"{e} | at {p:x}, after ops {prev}: {x[max(0, p - 16):p + 24].hex(' ')}") from None
        out.append((p, x[p], args))
        p = end
    return out, labels


def targets(x, ins, labels):
    return labels + [struct.unpack_from("<I", x, a)[0] for _, _, args in ins for k, a in args if k == "j"]


def savemap(x):
    """[(offset in the original script, offset here)] of a script built with one (see with_savemap), else []."""
    start = struct.unpack_from("<I", x)[0]
    if start < 8 or start % 4:
        return []
    last, = struct.unpack_from("<I", x, start - 4)
    n = last & 0xFFFF
    return [struct.unpack_from("<HH", x, start - 4 - 4 * (n - i)) for i in range(n)] if last >> 16 == MAP_MAGIC else []


def with_savemap(x, edits):
    """assemble(x, edits) with a table before the first instruction that src/text.asm reads: save files hold script
    positions, and keep the original script's, so saves work in every build and in the Japanese game. The table: the
    points from which code has moved by another distance, as u16 original, u16 new; then a word MAP_MAGIC << 16 | count."""
    ins, labels = parse(x)
    if labels[0] % 4:
        raise ValueError("no room for an aligned save map: the code starts at an odd place")
    plain, _ = parse(assemble(x, edits))
    size, last = 0, None
    for (p, _, _), (q, _, _) in zip(ins, plain, strict=True):
        size, last = size + (q - p != last or p == labels[0]), q - p
    room = 4 * size + 4
    table, last = b"", None
    for (p, _, _), (q, _, _) in zip(ins, plain):
        if q - p != last or p == labels[0]:
            table += struct.pack("<HH", p, q + room)
        last = q - p
    out = assemble(x, [(labels[0], labels[0], table + struct.pack("<I", MAP_MAGIC << 16 | size)), *edits])
    assert [q for q, _, _ in parse(out)[0]] == [q + room for q, _, _ in plain]
    return out


def assemble(x, edits):
    """The file with edits [(start, end, bytes)] in place of x[start:end], labels and jump operands moved along.
    Edits lie inside instructions; a target that is no instruction start (0.zpk's table, docs/re/script.md) stays."""
    ins, labels = parse(x)
    edits = sorted(edits)
    ends, shift = [0], [0]
    for start, end, new in edits:
        assert ends[-1] <= start <= end and labels[0] <= start, f"edit {start:x}-{end:x} overlaps or is outside the code"
        ends.append(end)
        shift.append(shift[-1] + len(new) - (end - start))

    def moved(p):
        return p + shift[bisect.bisect_right(ends, p) - 1]

    starts = {p for p, _, _ in ins} | {len(x)}
    out, at = bytearray(), 0
    for start, end, new in edits:
        out += x[at:start] + new
        at = end
    out += x[at:]
    for a in [i * 4 for i in range(len(labels))] + [a for _, _, args in ins for k, a in args if k == "j"]:
        target, = struct.unpack_from("<I", x, a)
        if target in starts:
            struct.pack_into("<I", out, moved(a), moved(target))
    return bytes(out)


def main(argv):
    if argv[:1] == ["dump"] and len(argv) == 2:
        x = Path(argv[1]).read_bytes()
        for p, op, args in parse(x)[0]:
            vals = []
            for k, a in args:
                if k == "s":
                    vals.append(repr(x[a:x.index(0, a)].decode("cp932", "replace")))
                elif k == "j":
                    vals.append(f"->{struct.unpack_from('<I', x, a)[0]:x}")
                else:
                    vals.append(str(read_w(x, a)) if k == "w" else f"{x[a]:02x}")
            print(f"{p:5x} {op:02x}", *vals)
    elif argv[:1] == ["check"] and len(argv) > 1:
        bad, errs, ops = 0, collections.Counter(), collections.Counter()
        files = [f for d in argv[1:] for f in sorted(Path(d).glob("*.zpk"))]
        for f in files:
            x = f.read_bytes()
            try:
                ins, labels = parse(x)
                starts = {p for p, _, _ in ins} | {len(x)}
                # 0.zpk keeps data and stub code between the label table and labels[0]: left verbatim
                wild = [t for t in targets(x, ins, labels) if labels[0] <= t < len(x) and t not in starts]
                if wild:
                    raise Unknown(f"jump into the middle of an instruction: {wild[0]:x}")
                ops.update(o for _, o, _ in ins)
            except Unknown as e:
                bad += 1
                errs[str(e).split(" | ")[0]] += 1
                if errs[str(e).split(" | ")[0]] == 1:
                    print(f.name, e)
        print(f"{len(files)} files, {bad} failed; {sum(ops.values())} instructions, {len(ops)} opcodes")
        for e, n in errs.most_common(12):
            print(f"{n:5d} {e}")
        sys.exit(1 if bad or not files else 0)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
