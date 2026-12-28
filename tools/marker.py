"""Marker build: every string says its own id and fills its box to the last pixel of tools/width_gate.py's budget.

  python -X utf8 tools/marker.py [OUT.iso]     default build/marker.iso; script/ stays as it is

A line ends in "|": the last thing that must still be seen. The subtitle lines of s1_1 (the first scenes) are the
torture lines instead: every letter, double spaces, two-byte characters among them."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build  # noqa: E402
import check_rom  # noqa: E402
import font  # noqa: E402
import script_text  # noqa: E402
import width_gate  # noqa: E402

FILL = "The quick brown fox jumps over the lazy dog while five wizards mix a jug of liquid quartz " * 2
TORTURE = [" !\"#$%&'()*+,-./0123456789:;<=>?@", "ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`", "abcdefghijklmnopqrstuvwxyz{|}~",
           font.SPECIAL, "Double  spaces.  Two-byte: 誠、世界Ａ end", "WWWWMMMM@@@@ iiiilllljjjj 11111 fifflly"]


def fill(start, room, most=10 ** 6):
    """start and filler words, exactly room pixels wide with a | at the end (fewer than most bytes)."""
    text = start + " "
    left, table = room - width_gate.px(text + "|"), font.widths()
    for c in FILL:
        if left < table[ord(c)] or len(text) >= most - 1:
            break
        text, left = text + c, left - table[ord(c)]
    dots = max(0, min(left // table[ord(".")], most - 1 - len(text)))
    return text + "." * dots + "|"


def marker(e, box, full=True):
    if box == "icon":
        return ""
    if box == "speaker":
        return NAMES[e["jp"]]
    room, count = width_gate.BOXES[box]
    ident = e["id"].removesuffix("_log") + ("L" if e["id"].endswith("_log") else "")
    if box == "log":
        return (f"{ident} {FILL}{FILL}")[:script_text.MAX_LOG - 3 if full else 60] + "|"
    if box == "sub":
        shown = e["jp"].split("[next]")
        most = min(252 // (2 * len(shown)) - 1, 999 if full else 30)
        return "[next]".join(f"{fill(ident, room, most)}[n]{fill('line 2', room, most)}" for _ in shown)
    if box in ("choice1", "choice2"):
        return f"{fill(ident, room)}[n]{fill('line 2', room)}"
    if box == "title":
        return fill(ident, room, 62)
    if box == "percent":
        return "Endings seen: %3d%%"
    fixed = {"slash": "/", "bracket": e["jp"], "unknown": "?",
             "yesno": {"24e370": "Yes", "24e380": "No"}.get(e["id"])}
    if box in fixed:
        return fixed[box]
    if box in ("msg", "ending", "song"):
        moves = e["id"] not in STUCK
        return fill(ident, room, 10 ** 6 if moves else e["room"] - 1)
    return NAMES.get(e["jp"]) or fill(ident, room if ident == LONG_NAME else 100)


NAMES = {"誠": "Makoto", "世界": "Sekai", "言葉": "Kotonoha"}
LONG_NAME = "name_06"  # one speaker shows the name box full (tools/debug/boxes.py s1_5_10): names take room in scripts
STUCK = set()  # strings of the ELF that code points to: they can't move, so their room is all they have


def markers():
    """script/ with a marker as the English of every entry."""
    import elf
    x = script_text.original_elf()
    refs = elf.references(x)
    STUCK.update(f"{a:x}" for a, *_ in elf.strings(x) if {k for k, _ in refs.get(a, [("", 0)])} != {"ptr"})
    docs = script_text.load()
    size = {p: sum(len(e["jp"]) for e in d["entries"]) for p, d in docs.items()}
    where = {id(e): p for p, d in docs.items() for e in d["entries"]}
    for e, box in width_gate.grouped(docs):
        e["en"] = marker(e, box, size[where[id(e)]] < 1000)  # a script may unpack to 0x8080 bytes: short ones there
    first = [e for e in docs["1/1_A00.json"]["entries"] if e["box"] == "sub" and "[next]" not in e["jp"]]
    for e, a, b in zip(first, TORTURE[::2], TORTURE[1::2]):
        e["en"] = f"{a}[n]{b}"
    return docs


def main(argv):
    check_rom.check()
    out = Path(argv[0]) if argv else ROOT / "build/marker.iso"
    out.parent.mkdir(exist_ok=True)
    print(f"{out.name}: SHA-1 {build.build(out, build.english(markers()))}")


if __name__ == "__main__":
    main(sys.argv[1:])
