"""String viewer: show script and dialog strings through the game's own subtitle, backlog, choice and message boxes.

  python -X utf8 tools/debug/viewer.py [--iso ISO] [--out DIR] [--jobs N] [--per N] ID|SCRIPT|all|msg ...

ID      a text id: s<L>_<NUM>_<HEX>, the offset of a subtitle entry (its type byte) or of a choice op, or an ELF address
SCRIPT  s<L>_<NUM>: every string of that script
msg     the dialog strings of the ELF; all: everything

Every shown string is logged as "TEXT <id>" for textcover.py and shot as t<id>.png in DIR/<block>/.
Text ids: ELF address, or (layer - 1) << 26 | NUM << 16 | offset | 0x80000000. `ids` as the only argument lists them.
Speaker names and chapter titles show elsewhere: backlog and save list (tools/debug/save.py --title).
"""
import argparse
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
sys.path.append(str(ROOT / "tools/debug"))
import disc  # noqa: E402
import scn  # noqa: E402
import scripts  # noqa: E402
from skill import SKILL  # noqa: E402

sys.path.append(str(Path(SKILL) / "scripts"))
from pool import run_cmd, run_pool  # noqa: E402

ORIGINAL = "rom/School Days LxH (Japan).iso"
MSG = [(0x206B00, 13), (0x206B38, 4), (0x2069D8, 29)]  # pointer tables of the message boxes: address, count
FILM = 24  # time codes are minutes:seconds:frames of 24 fps film; the clock counts 1/60 s


def text_id(layer, num, off):
    return 0x80000000 | (layer - 1) << 26 | num << 16 | off


def clock(x, p):
    m, s, f = map(int, x[p:x.index(0, p)].split(b":"))
    return (m * 60 + s) * 60 + f * 60 // FILM


def entries(x):
    """[(kind, offset, clock)] of one script."""
    out = []
    for p, op, args in scn.parse(x)[0]:
        if op & 0x7F == 0x54:
            out.append(("choice", p, 0))
        elif op & 0x7F == 0x7D:
            i = 0
            while i < len(args):
                kind = x[args[i][1]]
                out.append(("log" if kind == 5 else "sub", args[i][1], clock(x, args[i + 1][1])))
                i += 1 + scn.ENTRY[kind]
    return out


def pointers(elf):
    return [struct.unpack_from("<I", elf, a + 4 * i - 0xFF000)[0] for a, n in MSG for i in range(n)]


def message_lines():
    return sorted(set(pointers((ROOT / "work/disc/SLPM_670.15").read_bytes())))


def built(iso, wanted):
    """{(layer, num): script} of another image, whose text may have other lengths."""
    with open(iso, "rb") as f:
        fs = disc.files(f)
        tables = {layer: disc.afs(f, fs[path][0]) for layer, path in ((1, "SN.AFS"), (2, "SN2.AFS"))}
        return {(layer, num): disc.unlzss(disc.read(f, fs[("SN.AFS", "SN2.AFS")[layer - 1]][0],
                                                    tables[layer][num + 1][2], tables[layer][num + 1][1]))
                for layer, num in wanted}


def wanted(names):
    """({(layer, num): entries}, message addresses)"""
    full, some, msgs = set(), {}, []
    for n in names:
        m = re.fullmatch(r"s([12])_(\d+)(?:_([0-9a-f]+))?", n)
        if n == "msg":
            msgs = message_lines()
        elif re.fullmatch(r"(0x)?[0-9a-f]{6}", n):
            msgs.append(int(n, 16))
        elif not m:
            if n != "all":
                sys.exit(f"viewer: {n}: not an id or a script\n{__doc__}")
            msgs = message_lines()
        elif m[3]:
            some.setdefault((int(m[1]), int(m[2])), set()).add(int(m[3], 16))
        else:
            full.add((int(m[1]), int(m[2])))
    todo = {}
    for layer, num, _, x in scripts.scripts():
        pick = some.get((layer, num), set())
        if "all" in names or (layer, num) in full or pick:
            es = [e for e in entries(x) if not pick or e[1] in pick]
            if len(pick) > len(es):
                sys.exit(f"viewer: s{layer}_{num}: no entry at one of {sorted(map(hex, pick))}")
            todo[layer, num] = es
    return todo, msgs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", nargs="+")
    ap.add_argument("--iso", default=ORIGINAL)
    ap.add_argument("--out", default="work/qa/view")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--per", type=int, default=600, help="strings per emulator run")
    ap.add_argument("--noshot", action="store_true", help="log only (a shot is about 200 KB)")
    a = ap.parse_args()
    if a.what == ["ids"]:
        for layer, num, name, x in scripts.scripts():
            for kind, off, _ in entries(x):
                print(f"{text_id(layer, num, off):x}\ts{layer}_{num}_{off:x}\t{kind}\t{name}")
        return 0
    todo, msgs = wanted(a.what)
    here = {key: {e[1]: e[1] for e in es} for key, es in todo.items()}  # offset in the original -> in this image
    moved = {}  # the same for the dialog strings' addresses
    if Path(a.iso).resolve() != (ROOT / ORIGINAL).resolve():
        old = {(layer, num): x for layer, num, _, x in scripts.scripts() if (layer, num) in todo}
        for key, y in built(a.iso, todo).items():
            here[key] = {e[1]: new[1] for e, new in zip(entries(old[key]), entries(y), strict=True)}
        with open(a.iso, "rb") as f:
            elf = disc.read(f, *disc.files(f)["SLPM_670.15"])
        moved = dict(zip(pointers((ROOT / "work/disc/SLPM_670.15").read_bytes()), pointers(elf)))
    out = Path(a.out).resolve()
    blocks, room = {}, 0  # name -> (layer, lua rows, ids)
    items = [((1, 1), [("msg", msgs[i:i + 3], 0) for i in range(0, len(msgs), 3)])] if msgs else []
    for (layer, num), es in items + sorted(todo.items()):
        for i in range(0, len(es), a.per):
            part = es[i:i + a.per]
            if len(part) > room or not blocks or next(reversed(blocks.values()))[0] != layer:
                blocks[f"b{len(blocks):03d}"] = (layer, [], set())
                room = a.per
            room -= len(part)
            _, rows, ids = next(reversed(blocks.values()))
            rows.append(f"{{num={num}")
            for kind, off, at in part:
                if kind == "msg":
                    ids.update(off)
                    lines = [moved.get(i, i) for i in off]
                    rows[-1] += f",{{kind='msg',id={{{','.join(map(str, off))}}},lines={{{','.join(map(str, lines))}}}}}"
                else:
                    ids.add(text_id(layer, num, off))
                    rows[-1] += f",{{kind='{kind}',id={text_id(layer, num, off)},off={here[layer, num][off]},at={at}}}"
            rows[-1] += "}"

    def run(name):
        layer, rows, ids = blocks[name]
        d = out / name
        d.mkdir(parents=True, exist_ok=True)
        for old in d.glob("t*.png"):
            old.unlink()
        view = d / "view.lua"
        view.write_text(f"return {{layer='{layer}',\n" + ",\n".join(rows) + "}\n", encoding="utf-8")
        rc = run_cmd([sys.executable, "-X", "utf8", str(ROOT / "tools/skill.py"), "emu.py", a.iso, "--out", str(d),
                      "--script", str(ROOT / "tools/debug/warp.lua"), "--var", "SCENE='view'", "--var",
                      f"VIEW='{view.as_posix()}'", "--frames", "200000", "--timeout", "1500",
                      *(["--var", "NOSHOT=1"] if a.noshot else [])], d / "emu.log", 1600)
        log = (d / "log.txt").read_text(encoding="utf-8", errors="replace") if (d / "log.txt").exists() else ""
        missing = ids - {int(i, 16) for i in re.findall(r"^TEXT ([0-9a-f]+)$", log, re.M)}
        if missing:
            print(f"{name}: {len(missing)} strings not shown, first {min(missing):x}")
        return rc or bool(missing)

    res = run_pool(list(blocks), run, workers=a.jobs)
    bad = [n for n, r in res.items() if r != "ok"]
    print(f"{sum(len(b[2]) for b in blocks.values())} strings in {len(blocks)} runs -> {out}; failed: {bad or 'none'}")
    return 1 if bad or not blocks else 0


if __name__ == "__main__":
    sys.exit(main())
