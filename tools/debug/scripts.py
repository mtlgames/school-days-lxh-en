"""Which script is it, and where does something happen: numbers for warp.lua scene names.

  python -X utf8 tools/debug/scripts.py find NAME       scripts whose name contains NAME, as scene names (s1_143 ...)
  python -X utf8 tools/debug/scripts.py text TEXT       instructions whose strings contain TEXT, as s<L>_<NUM>_<HEX>
  python -X utf8 tools/debug/scripts.py op HEX [W0]     instructions with that opcode (and first operand)
  python -X utf8 tools/debug/scripts.py movie NAME      instructions that play an MV*.AFS entry whose name contains NAME
  python -X utf8 tools/debug/scripts.py dead            scripts the game can't reach

Needs work/disc/SN and SN2 (tools/disc.py x work/disc SN SN2)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import disc  # noqa: E402
import scn  # noqa: E402

MOVIE_OPS = (0x74, 0x79)  # first operand: index in MV.AFS / MV2.AFS


def names(archive):
    with open(disc.ISO, "rb") as f:
        files = disc.files(f)
        lba = next(v[0] for k, v in files.items() if k.upper().startswith(archive + ".AFS"))
        return [n for n, _, _ in disc.afs(f, lba)]


def scripts():
    """(layer, number, name, bytes) of every script. Entry 0 of the archive is no script: number = index - 1."""
    for layer, archive in ((1, "SN"), (2, "SN2")):
        for i, name in enumerate(names(archive)):
            if name.endswith(".zpk"):
                yield layer, i - 1, name, (ROOT / "work/disc" / archive / name).read_bytes()


def dead():
    """Scripts no 02/04/76 op reaches from script 0 of either layer, as [(layer, number, name)]."""
    calls, every = {}, []
    for layer, num, name, x in scripts():
        every.append((layer, num, name))
        calls[layer, num] = {(2, 0) if op & 0x7F == 0x76 else (layer, scn.read_w(x, args[0][1]))
                             for _, op, args in scn.parse(x)[0] if op & 0x7F in (2, 4, 0x76)}
    seen, todo = set(), [(1, 0), (2, 0)]
    while todo:
        s = todo.pop()
        if s not in seen:
            seen.add(s)
            todo += calls[s]
    return [s for s in every if s[:2] not in seen]


def main(argv):
    if argv == ["dead"]:
        for layer, num, name in dead():
            print(f"s{layer}_{num}\t{name}")
        return
    if len(argv) < 2 or argv[0] not in ("find", "text", "op", "movie"):
        sys.exit(__doc__)
    cmd, key = argv[0], argv[1]
    mv = {1: names("MV"), 2: names("MV2")} if cmd == "movie" else None
    for layer, num, name, x in scripts():
        if cmd == "find":
            if key.lower() in name.lower():
                print(f"s{layer}_{num}\t{name}")
            continue
        for p, op, args in scn.parse(x)[0]:
            w0 = scn.read_w(x, args[0][1]) if args and args[0][0] == "w" else None
            if cmd == "text":
                hit = next((s for k, a in args if k == "s"
                            and key in (s := x[a:x.index(0, a)].decode("cp932", "replace"))), None)
            elif cmd == "op":
                hit = "" if op & 0x7F == int(key, 16) and (len(argv) < 3 or w0 == int(argv[2])) else None
            else:
                hit = mv[layer][w0] if op & 0x7F in MOVIE_OPS and 0 <= w0 < len(mv[layer]) else None
                hit = hit if hit and key.lower() in hit.lower() else None
            if hit is not None:
                print(f"s{layer}_{num}_{p:x}\t{name}\t{hit}")


if __name__ == "__main__":
    main(sys.argv[1:])
