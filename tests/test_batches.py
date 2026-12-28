"""School Days translation adapter regressions."""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import batches as b
import script_text
from translate import fit


def test_coverage():
    assert b.needs_english({"box": "sub", "jp": "……", "en": ""})
    assert not b.needs_english({"box": "sub", "jp": "……", "same": "a", "en": ""})
    assert not b.needs_english({"box": "icon", "jp": "Ｓ", "en": ""})


def test_breaks():
    e = dict(id="a", box="sub", jp="あ[n]い[next]う", whole="あいう")
    assert not b.problems(e, "A B[next]C", [])
    for en in ("A[n]B[n]C", "A[next]", "A[next]B[n]C[n]D", "A B C", "A[next]B[next]C"):
        assert b.problems(e, en, [])
    assert b.problems(dict(id="a", box="log", jp="あ"), "a"*254, [])


def test_choice_fit():
    short = dict(id="a", box="choice", jp="あ")
    narrow = dict(short, dup="group")
    text = "Maybe we could go together this time."
    assert not b.problems(short, text, [])
    assert b.problems(narrow, text, [])
    wrapped = fit(narrow, text)
    assert " ".join(b.lines(wrapped)) == text
    assert not b.problems(narrow, wrapped, [])


def test_speaker_labels():
    names = {e["jp"]: e["en"] for e in script_text.load()["names.json"]["entries"]}
    assert {k: names[v] for k, v in script_text.SPEAKER_FIX.items()} == {
        "s1_23_ddd": "Kotonoha", "s1_193_879": "Hikari", "s1_288_37b": "Makoto",
        "s2_590_305": "Kokoro", "s2_813_77e": "Setsuna", "s2_813_7de": "Makoto"}


def test_school_terms():
    terms = b.glossary()
    for jp, good, bad in [
        ("メール", "She texted me.", "She emailed me."),
        ("メール", "A message.", "A letter."),
        ("フォークダンス", "Folk dancing", "Square dancing"),
        ("ホームルーム", "Homeroom", "Assembly"),
        ("委員長", "Class Rep", "Chair"),
        ("休憩所設営", "Setting up the rest area", "Setting up the lounge"),
    ]:
        entry = dict(id="a", box="sub", jp=jp)
        assert not b.problems(entry, good, terms)
        assert any(p.startswith("glossary:") for p in b.problems(entry, bad, terms))
    entries = b.index()
    for key in ("s2_806_4c0", "s2_57_17c9"):  # Airmail and Nanami's elliptical reply.
        assert not b.problems(entries[key], entries[key]["en"], terms)
    e = entries["s1_597_cab"]
    assert "glossary: 休憩所 -> rest area" in b.problems(e, e["en"].replace("rest area", "lounge"), terms)


def test_ui():
    e = dict(id="23f918", box="ui", jp="エンディング達成率　%3d％")
    assert not b.problems(e, "Endings unlocked: %3d%%", [])
    assert b.problems(e, "Endings unlocked: %3d%", [])
    assert b.problems(dict(id="24e6d0", box="ui", jp="？"), "!", [])
