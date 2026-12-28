"""The game's text as JSON in script/, and back into the scripts and the ELF.

  python -X utf8 tools/script_text.py dump    write the files script/ lacks (never touches one that exists)
  python -X utf8 tools/script_text.py check   every script and the ELF, written again from script/'s Japanese, must equal
                                              the original, and the files must hold what the disc holds

script/1/NAME.json, script/2/NAME.json: one file per script of SN.AFS and SN2.AFS; names.json: speakers; elf.json.
Entry: id     s<layer>_<script number>_<hex offset>, as in tools/debug/viewer.py; .N = option N of a choice; _log below
       box    sub (subtitle), log (backlog only), choice, title, name; in elf.json the groups of tools/elf.py
       jp     [n] = second line of the box (0 or 1 a page, free in English), [next] = the next page, timed by the voice
              (as many in English as in Japanese)
       whole  only for the round trip: the backlog's text where it is not the pages joined. The build joins the English
       same   this line is that entry again: no English needed; an en here overrides it
       dup    options of one choice
       room   ELF: bytes it has, NUL included
An entry <id>_log follows a subtitle whose backlog text says more than the pages; without English, the pages are used."""
import json
import re
import struct
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import disc  # noqa: E402
import elf  # noqa: E402
import font  # noqa: E402
import scn  # noqa: E402

SCRIPT = ROOT / "script"
LAYERS = {1: "SN.AFS", 2: "SN2.AFS"}
ELF = "SLPM_670.15"
MAX_SCRIPT = 0x8080  # bytes the game has for an unpacked script (docs/re/debug.md)
MAX_LOG = 254  # bytes of a backlog slot, NUL included; src/text.asm cuts what is longer
SAME = 8  # characters: a first or last line this long is the same line wherever it is said again
NOISE = re.compile(r"[\s　、。…！？]")
# Source labels contradict the conversation here (docs/re/script.md). Apply only to English.
SPEAKER_FIX = {"s1_23_ddd": "言葉", "s1_193_879": "光", "s1_288_37b": "誠",
               "s2_590_305": "心", "s2_813_77e": "刹那", "s2_813_7de": "誠"}


def originals():
    """[(layer, entry index, name, packed bytes)] of every script."""
    with open(disc.ISO, "rb") as f:
        fs = disc.files(f)
        return [(layer, i, name, disc.read(f, fs[path][0], size, off)) for layer, path in LAYERS.items()
                for i, (name, off, size) in enumerate(disc.afs(f, fs[path][0])) if name.endswith(".zpk")]


def original_elf():
    with open(disc.ISO, "rb") as f:
        return disc.read(f, *disc.files(f)[ELF])


def carriers(x):
    """[(offset, kind, parts)] of the text in one script. For a "sub", parts is [(entry type, offset of its type byte,
    offset after its times, end, strings)]: a line and the pages that follow it. Else [(offset, string)]."""
    out = []

    def text(a):
        return x[a:x.index(0, a)].decode("cp932")

    for p, op, args in scn.parse(x)[0]:
        strings = [a for k, a in args if k == "s"]
        if op & 0x7F == 0x7D:
            i = 0
            while i < len(args):
                at = args[i][1]
                kind, offs = x[at], [a for _, a in args[i + 1:i + 1 + scn.ENTRY[x[at]]]]
                i += 1 + len(offs)
                body = offs[1 if kind == 5 else 2:]
                part = kind, at, body[0], x.index(0, body[-1]) + 1, [text(a) for a in body]
                if kind in (2, 4):
                    out[-1][2].append(part)
                else:
                    out.append((at, "sub", [part]))
        elif op & 0x7F in (0x54, 0x31, 0x32):
            out.append((p, "choice", [(a, text(a)) for a in strings]))
        elif op & 0x7F == 0x55:
            out.append((p, "title", [(strings[0], text(strings[0]))]))
        elif strings and not all(re.fullmatch(r"[@\d:.]+", text(a)) for a in strings):
            raise ValueError(f"op {op:02x} at {p:x}: text that is no time code: {[text(a) for a in strings]}")
    return out


def pages(parts):
    """[[line, ...], ...] as shown, one item per timed page. A backlog-only head (type 5) shows none itself."""
    return [s[1:-1] if kind in (1, 3) else s for kind, _, _, _, s in parts if kind != 5]


def entries(prefix, x):
    out = []
    for at, box, parts in carriers(x):
        ident = f"{prefix}_{at:x}"
        if box != "sub":
            for n, (_, s) in enumerate(parts):
                e = {"id": ident if box == "title" else f"{ident}.{n}", "box": box, "jp": s, "en": ""}
                out.append(e | {"dup": ident} if len(parts) > 1 else e)
            continue
        shown, speaker, whole = pages(parts), parts[0][4][0], parts[0][4][-1]
        if not shown:
            out.append({"id": ident, "speaker": speaker, "box": "log", "jp": whole, "en": ""})
            continue
        e = {"id": ident, "speaker": speaker, "box": "sub", "jp": "[next]".join(map("[n]".join, shown))}
        joined = "".join(map("".join, shown))
        extra = whole and NOISE.sub("", joined) != NOISE.sub("", whole)  # empty: two lines the backlog lacks
        if whole != joined and not extra:
            e["whole"] = whole
        out.append(e | {"en": ""})
        if extra:
            out.append({"id": ident + "_log", "speaker": speaker, "box": "log", "jp": whole, "en": ""})
    for e in out:
        assert not re.search(r"[\[\]\t\n]", re.sub(r"\[n\]|\[next\]", "", e["jp"])), e
    return out


def mark_same(files):
    """Give an entry "same" where the line stands beside the same line as an earlier one; titles by their text alone."""
    seen = {}
    for es in files:
        keys = [(e["box"], e.get("speaker"), e["jp"], e.get("whole")) for e in es]
        for i, (e, key) in enumerate(zip(es, keys)):
            if e["box"] == "choice":
                continue
            near = [(side, key, keys[j] if 0 <= j < len(keys) else None) for side, j in ((0, i - 1), (1, i + 1))]
            near = [k for k in near if k[2] or len(e["jp"]) >= SAME or e["box"] == "title"]
            if e["box"] == "title":
                near = [key]
            first = next((seen[k] for k in near if k in seen), None)
            if first:
                e["same"] = first
            for k in near:
                seen.setdefault(k, first or e["id"])


def read_one(prefix, raw):
    """(entries of one packed script, whether they give the script back byte for byte)."""
    x = disc.unlzss(raw)
    es = entries(prefix, x)
    return es, apply(prefix, x, {e["id"]: (e["jp"], e.get("whole")) for e in es}, {}, joiner="") == x


def extract():
    """({path under script/: document} of the whole game, names of the files whose round trip fails)."""
    docs, speakers, broken = {}, {}, []
    files = originals()
    with Pool(4) as pool:
        done = pool.starmap(read_one, [(f"s{layer}_{index - 1}", raw) for layer, index, _, raw in files], 32)
    for (layer, _, name, _), (es, whole) in zip(files, done):
        if es:
            docs[f"{layer}/{Path(name).stem}.json"] = {"entries": es}
        if not whole:
            broken.append(f"{LAYERS[layer]} {name}")
    docs = dict(sorted(docs.items()))
    mark_same([d["entries"] for d in docs.values()])
    for d in docs.values():
        for e in d["entries"]:
            if e.get("speaker"):
                speakers.setdefault(e["speaker"], f"name_{len(speakers) + 1:02d}")
    docs["names.json"] = {"entries": [{"id": i, "box": "name", "jp": s, "en": ""} for s, i in speakers.items()]}
    x = original_elf()
    es = [{"id": f"{a:x}", "box": box, "jp": s.decode("cp932"), "en": "", "room": room}
          | ({"same": speakers[s.decode("cp932")]} if box == "speaker" else {}) for a, box, s, room in elf.strings(x)]
    docs["elf.json"] = {"entries": es}
    if apply_elf(x, {e["id"]: (e["jp"], None) for e in es}) != x:
        broken.append(ELF)
    return docs, broken


def write(path, doc):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def load():
    return {p.relative_to(SCRIPT).as_posix(): json.loads(p.read_text(encoding="utf-8"))
            for p in sorted(SCRIPT.rglob("*.json"))}


def english(docs):
    """({id: (text, None)}, {speaker: name}) for apply(); what has no English is left out."""
    every = {e["id"]: e for d in docs.values() for e in d["entries"]}
    text = {i: e["en"] or ("same" in e and every[e["same"]]["en"]) for i, e in every.items()}
    return ({i: (font.latin(t), None) for i, t in text.items() if t},
            {e["jp"]: font.latin(e["en"]) for e in docs["names.json"]["entries"] if e["en"]})


def encode(s):
    """Shift-JIS as the game has it. English has gone through font.latin first; a choice may have two lines."""
    return s.replace("[n]", "\n").encode("cp932") + b"\0"


def apply(prefix, x, text, names, joiner=" "):
    """The unpacked script with text {id: (text, whole; None: the pages joined)}; what is not in it stays Japanese."""
    edits = []
    for at, box, parts in carriers(x):
        ident = f"{prefix}_{at:x}"
        if box != "sub":
            for n, (a, s) in enumerate(parts):
                new, _ = text.get(ident if box == "title" else f"{ident}.{n}", (None, None))
                if new is not None:
                    edits.append((a, a + len(encode(s)), encode(new)))
            continue
        original = parts[0][4][0]
        speaker = names.get(SPEAKER_FIX.get(ident, original), names.get(original, original))
        whole = parts[0][4][-1]
        shown = pages(parts)
        if ident in text:
            new, log = text[ident]
            if shown:
                shown = [page.split("[n]") for page in new.split("[next]")]
                if len(shown) != len(pages(parts)) or max(map(len, shown)) > 2:
                    raise ValueError(f"{ident}: needs {len(pages(parts))} pages of one or two lines: {new!r}")
                new = joiner.join(map(joiner.join, shown)) if log is None else log
            whole = text.get(ident + "_log", (new,))[0]
            if len(encode(whole)) > MAX_LOG:
                raise ValueError(f"{ident}: {len(encode(whole))} bytes in the backlog, it has room for {MAX_LOG}")
        shown = iter(shown)
        for kind, start, body, end, _ in parts:
            lines = [] if kind == 5 else next(shown)
            if kind in (2, 4):
                kind, new = 2 * len(lines), lines
            else:
                kind, new = 5 if kind == 5 else 2 * len(lines) - 1, [speaker, *lines, whole]
            edits += (start, start + 1, bytes([kind])), (body, end, b"".join(map(encode, new)))
    out = scn.assemble(x, edits)
    if out != x:
        out = scn.with_savemap(x, edits)
    if len(out) > MAX_SCRIPT:
        raise ValueError(f"{prefix}: {len(out)} bytes unpacked, the game has room for {MAX_SCRIPT}")
    return out


def apply_elf(x, text):
    """The ELF with text {id: (text, _)}. What outgrows its room moves to elf.FREE if only pointer words refer to it; the
    three speaker names share their 24 bytes."""
    out, (free, end) = bytearray(x), elf.FREE

    def put(a, new, room):
        out[a - elf.BASE:a - elf.BASE + room] = new.ljust(room, b"\0")

    refs = None
    speakers = []
    for a, box, old, room in elf.strings(x):
        new = encode(text[f"{a:x}"][0]) if f"{a:x}" in text else old + b"\0"
        if box == "speaker":
            speakers.append((a, new))
        elif len(new) <= room:
            if f"{a:x}" in text:
                put(a, new, room)
        else:
            refs = refs or elf.references(x)
            if {kind for kind, _ in refs[a]} != {"ptr"} or free + len(new) > end:
                raise ValueError(f"{a:x}: {len(new)} bytes, room for {room}, can't move: {text[f'{a:x}'][0]!r}")
            put(a, b"", room)  # so a scan for leftover Japanese finds only live text
            put(free, new, len(new))
            for _, at in refs[a]:
                struct.pack_into("<I", out, at - elf.BASE, free)
            free += len(new) + 7 & ~7
    at, end = speakers[0][0], speakers[-1][0] + 8
    if all(len(new) <= 8 for _, new in speakers):
        for a, new in speakers:
            put(a, new, 8)
        return bytes(out)
    if sum(len(new) for _, new in speakers) > end - at:
        raise ValueError(f"the names the subtitle colours compare need more than {end - at} bytes: {speakers}")
    put(at, b"".join(new for _, new in speakers), end - at)
    for a, new in speakers:
        struct.pack_into("<H", out, elf.SPEAKER_REFS[a] - elf.BASE, at & 0xFFFF)  # the addiu after a lui 0x25
        at += len(new)
    return bytes(out)


def check():
    """Problems found: files that differ from a fresh extraction, scripts or ELF that don't come back byte for byte."""
    docs = load()
    fresh, broken = extract()
    bad = [f"{name}: the round trip changes it" for name in broken]
    bad += [f"{p}: missing or no such script" for p in docs.keys() ^ fresh.keys()]

    def source(doc):
        return [{k: v for k, v in e.items() if k != "en"} for e in doc["entries"]]

    bad += [f"{p}: differs from the disc" for p in docs.keys() & fresh.keys() if source(docs[p]) != source(fresh[p])]
    es = [e for d in docs.values() for e in d["entries"]]
    print(f"{len(docs)} files, {len(es)} entries, {sum('same' not in e for e in es)} of them to translate; "
          f"{len(bad)} problems")
    return bad


def main(argv):
    if argv == ["dump"]:
        docs, _ = extract()
        new =[p for p in docs if not (SCRIPT / p).exists()]
        for p in new:
            write(SCRIPT / p, docs[p])
        print(f"{len(new)} files written, {len(docs) - len(new)} were there and stay as they are")
    elif argv == ["check"]:
        bad = check()
        print("\n".join(bad[:20]))
        return bool(bad)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
