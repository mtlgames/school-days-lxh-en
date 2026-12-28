"""The text in script/: gives the original bytes back, and nothing Japanese in the scripts or the ELF is missing from it."""
import re
import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import build  # noqa: E402
import disc  # noqa: E402
import elf  # noqa: E402
import engine  # noqa: E402
import scn  # noqa: E402
import script_text  # noqa: E402

needs_dump = pytest.mark.skipif(not disc.ISO.exists(), reason="no dump in rom/")
WIDE = rb"[\x81-\x84\x88-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]"
FLOATS = {0x22B3A8, 0x2417F8, 0x24A428, 0x24DF04, 0x24DF59}  # numbers whose bytes read as Shift-JIS


@needs_dump
def test_script_files_give_the_original_back():
    assert script_text.check() == []


@needs_dump
def test_no_japanese_outside_the_script_strings():
    kana = re.compile(rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x96]|\x81[\x41-\x63]){3,}")
    for _, _, name, raw in script_text.originals():
        x = bytearray(disc.unlzss(raw))
        for _, _, args in scn.parse(bytes(x))[0]:
            for kind, a in args:
                if kind == "s":
                    x[a:x.index(0, a)] = bytes(x.index(0, a) - a)
        assert not kana.search(x), name


@needs_dump
def test_elf_text_is_covered():
    x = script_text.original_elf()
    known = [r[:2] for r in elf.TEXT + elf.UNUSED]
    assert all(a[1] <= b[0] for a, b in zip(sorted(known), sorted(known)[1:])), "ranges overlap"
    run = re.compile(rb"(?<=\0)(?:%s|[ -~])*(?:%s){2}[^\0]*" % (WIDE, WIDE))
    missed = {m.start() + elf.BASE for m in run.finditer(x, elf.DATA[0] - elf.BASE)}
    missed = {a for a in missed if not any(start <= a < end for start, end in known)}
    assert missed == FLOATS | {0x23FA30}  # eight bytes of number, then the song title at 23fa38
    refs = elf.references(x)
    for a, _, s, _ in elf.strings(x):
        assert a in refs or a in (0x24E540, 0x24E548), f"{a:x}: nothing refers to it"  # read as 24e538 + 8 * n
        assert not [r for r in range(a + 1, a + len(s)) if r in refs], f"{a:x}: something points inside it"


@needs_dump
def test_english_of_another_length():
    """Every string longer or shorter: targets still land on the same instructions, everything else stays."""
    _, index, _, raw = next(s for s in script_text.originals() if s[2] == "2_01_H06.zpk")
    x = disc.unlzss(raw)
    es = script_text.entries("s1_9", x)
    text = {e["id"]: (re.sub(r"[^\[\]next]+", "Some English, longer.", e["jp"]), None) for e in es}
    two = next(e["id"] for e in es if e["box"] == "sub" and "[" not in e["jp"])
    text[two] = "One line made[n]two", None
    y = script_text.apply("s1_9", x, text, {"誠": "Makoto"})
    (old, old_labels), (new, new_labels) = scn.parse(x), scn.parse(y)
    assert [op for _, op, _ in old] == [op for _, op, _ in new] and len(y) != len(x)

    def places(data, ins, labels):
        number = {p: n for n, (p, _, _) in enumerate(ins)} | {len(data): len(ins)}
        return [number.get(t, ("no instruction", t)) for t in scn.targets(data, ins, labels)]  # "jump 0" after the end

    assert places(x, old, old_labels) == places(y, new, new_labels)
    shown = {e["id"]: e for e in script_text.entries("s1_9", y)}
    assert len(shown) == len({e["id"] for e in es if not e["id"].endswith("_log")})
    e = next(e for e in shown.values() if e["jp"] == "One line made[n]two")
    assert e["whole"] == "One line made two"
    assert "誠" not in {e.get("speaker") for e in shown.values()}


@needs_dump
def test_page_count_and_room_are_enforced():
    _, index, _, raw = next(s for s in script_text.originals() if s[2] == "1_A00.zpk")
    x, ident = disc.unlzss(raw), "s1_1_d8"
    for bad in ("One page", "a[next]b[next]c", "a[n]b[n]c[next]d"):
        with pytest.raises(ValueError):
            script_text.apply("s1_1", x, {ident: (bad, None)}, {})
    with pytest.raises(ValueError):
        script_text.apply_elf(script_text.original_elf(), {"24e370": ("Much too long", None)})


def test_repeats_and_english():
    def line(i, jp, **more):
        return {"id": i, "box": "sub", "speaker": "A", "jp": jp, "en": ""} | more

    first, again = [line("a1", "x"), line("a2", "y")], [line("b1", "x"), line("b2", "y"), line("b3", "x")]
    script_text.mark_same([first, again])
    assert [e.get("same") for e in first + again] == [None, None, "a1", "a2", None]  # b3 stands elsewhere
    first[0]["en"], again[1]["en"] = "Ex", "Why"
    names = {"entries": [{"id": "name_01", "jp": "誠", "en": "Makoto"}]}
    text, speakers = script_text.english({"1": {"entries": first}, "2": {"entries": again}, "names.json": names})
    assert text == {"a1": ("Ex", None), "b1": ("Ex", None), "b2": ("Why", None), "name_01": ("Makoto", None)}
    assert speakers == {"誠": "Makoto"}


@needs_dump
def test_build_takes_the_english(monkeypatch):
    docs = script_text.load()
    for d in docs.values():
        for e in d["entries"]:
            e["en"] = ""
    monkeypatch.setattr(script_text, "load", lambda: docs)
    edits = build.english()
    assert edits.pop(script_text.ELF) == engine.patch_elf(script_text.original_elf())
    assert edits.pop(engine.FONT) and not any(edits.values())
    next(e for e in docs["1/1_A00.json"]["entries"] if e["id"] == "s1_1_170")["en"] = "She was in the next class"
    edits = build.english()
    assert list(edits["SN.AFS"]) == [2] and not edits["SN2.AFS"]
    assert b"She was in the next class\0" in disc.unlzss(edits["SN.AFS"][2])
