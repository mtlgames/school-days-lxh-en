"""The boxes the game draws text in, and the check that every English line fits (docs/boxes.tsv has the measured shots).

  python -X utf8 tools/width_gate.py               all English of script/, then the skill's boxes.py on docs/boxes.tsv
  python -X utf8 tools/width_gate.py px BOX TEXT   pixels of a text (lines split at [n]) and what the box has

A budget is in pixels at scale 1 (tools/font.py widths); a box drawn smaller has more of them."""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import font  # noqa: E402
import script_text  # noqa: E402
from skill import SKILL  # noqa: E402

# box: (pixels at scale 1, lines). Measured in the marker build (tools/marker.py), shots and reasons in docs/boxes.tsv
BOXES = {
    "sub": (592, 2),
    "log": (576, 9),       # the engine wraps it (src/text.asm WrapLine)
    "choice1": (592, 2),   # the only option
    "choice2": (284, 2),   # one of two, each centred in its half of the screen
    "title": (450, 1),     # save list, drawn at 11/12
    "name": (528, 1),      # backlog, between two-byte brackets
    "msg": (560, 1),       # dialog boxes draw at 5/6
    "ending": (504, 1),
    "percent": (380, 1),
    "yesno": (40, 1),
    "slash": (16, 1),
    "bracket": (24, 1),
    "unknown": (12, 1),    # an ending not seen yet: half as many of these as its name has bytes, so "?", not two-byte
    "song": (504, 1),
}
# Never in a text box of the game: the copies of three names that speakers are compared with, and the save's name in the
# console's own browser, two-byte Latin letters that stay as they are
NOT_DRAWN = "speaker", "icon"
BYTES = {"title": 64, "ending": 64}  # the save slot's field; a buffer on the stack below saved registers (0015bb44)
UI = {"23f918": "percent", "24e370": "yesno", "24e378": "slash", "24e380": "yesno", "24e528": "bracket",
      "24e530": "bracket", "24e6d0": "unknown"}


def group(e, options):
    """The box of an entry; options: {"dup" id: number of options of that choice}."""
    if e["box"] == "ui":
        return UI[e["id"]]
    if e["box"] == "choice":
        return "choice2" if options.get(e.get("dup"), 1) > 1 else "choice1"
    return e["box"]


def grouped(docs):
    """[(entry, box)] of everything in script/."""
    es = [e for d in docs.values() for e in d["entries"]]
    options = {}
    for e in es:
        if "dup" in e:
            options[e["dup"]] = options.get(e["dup"], 0) + 1
    return [(e, group(e, options)) for e in es]


def lines(text):
    return re.split(r"\[n\]|\[next\]", text)


def px(line):
    return font.width(font.latin(line.replace("%3d", "100").replace("%%", "%")).encode("cp932"))


def problems(text, box):
    """What is wrong with one English text in its box."""
    if box in NOT_DRAWN:
        return ["the console's browser needs the original text"] if box == "icon" else []
    room, count = BOXES[box]
    if box == "log":
        n = len(script_text.encode(font.latin(text)))
        return [f"{n} bytes, the backlog has {script_text.MAX_LOG}"] if n > script_text.MAX_LOG else []
    out = [f"{px(line)} px of {room}: {line}" for line in lines(text) if px(line) > room]
    for page in text.split("[next]"):
        if page.count("[n]") >= count:
            out.append(f"{page.count('[n]') + 1} lines, the box has {count}")
    size = len(script_text.encode(font.latin(text)))
    if size > BYTES.get(box, size):
        out.append(f"{size} bytes with the NUL, room for {BYTES[box]}")
    return out


def main(argv):
    if argv[:1] == ["px"]:
        for line in lines(argv[2]):
            print(px(line), "of", BOXES[argv[1]][0], line)
        return 0
    rows, bad = [], 0
    for e, box in grouped(script_text.load()):
        for p in problems(e["en"], box) if e["en"] else ():
            print(f"{e['id']} ({box}): {p}")
            bad += 1
        if box in NOT_DRAWN:
            continue
        rows.append("\t".join((e["id"], box, e["jp"].replace("[n]", "\\n").replace("[next]", "\\n"),
                               e["en"].replace("[n]", "\\n").replace("[next]", "\\n"))))
    text = ROOT / "work/boxes_text.tsv"
    text.parent.mkdir(exist_ok=True)
    text.write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(f"width gate: {len(rows)} strings, {bad} problems")
    rc = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/boxes.py"), str(text),
                         "docs/boxes.tsv"], cwd=ROOT, stdin=subprocess.DEVNULL).returncode
    return 1 if bad or rc else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
