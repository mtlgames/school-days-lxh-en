"""The shots docs/boxes.tsv names: every box with its marker text, from tools/marker.py's build.

  python -X utf8 tools/debug/boxes.py [--iso build/marker.iso] [NAME ...]     default: all, into work/qa/boxes/NAME.png

Exit 1 if a run fails or a shot is missing. Also run it on the finished English build to compare (--out DIR)."""
import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import marker  # noqa: E402
from skill import SKILL  # noqa: E402
from width_gate import BOXES  # noqa: E402

sys.path.append(str(Path(SKILL) / "scripts"))
from pool import run_cmd, run_pool  # noqa: E402

SAVE = ROOT / "work/saves/base.ps2"  # written by the game: tools/debug/regen.py
TITLE = BOXES["title"][0], 62  # pixels, bytes

# name: (warp scene, frame of the shot, more --var ...). Frames as in scenes.tsv, plus time for the last fade
RUNS = {
    "endlist": ("endlist", 900),
    "endlist_end": ("endlist_end", 1400),
    "endlist_locked": ("endlist", 900, "LOCKED=1"),
    "music": ("music_play", 1100),
    "music_end": ("music_end", 1400),
    "backlog": ("backlog", 1700),
    "save_list": ("load_empty", 1200),  # with a card whose slots all have the widest title
    "dialog_quit": ("pause_title", 1650),
    "dialog_format": ("save_format", 1700),
    "choice": ("choice", 560),
    "choice_cursor": ("choice_cursor", 660),
}
# text ids for tools/debug/viewer.py: torture lines, subtitles, one and two options, a dialog line, a full backlog with
# the widest speaker name, a line of three pages
VIEW = ["s1_1_d8", "s1_1_170", "s1_1_1da", "s1_1_250", "s2_1_128", "s1_5_10", "s1_5_361", "s1_18_7a2", "23ba40",
        "s1_552_8a"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*")
    ap.add_argument("--iso", default="build/marker.iso")
    ap.add_argument("--out", default="work/qa/boxes")
    a = ap.parse_args()
    out = Path(a.out).resolve()

    def run(name):
        if name == "view":
            rc = run_cmd([sys.executable, "-X", "utf8", str(ROOT / "tools/debug/viewer.py"), "--iso", a.iso, "--out",
                          str(out / "view"), "--jobs", "1", *VIEW], out / "view.log", 3600)
            for shot in (out / "view").glob("b*/t*.png"):
                shutil.copy(shot, out / shot.name)
            return rc
        scene, frame, *more = RUNS[name]
        d = out / name
        shutil.rmtree(d, ignore_errors=True)  # also the last run's memory card
        d.mkdir(parents=True)
        cmd = [sys.executable, "-X", "utf8", str(ROOT / "tools/skill.py"), "emu.py", a.iso, "--out", str(d),
               "--script", str(ROOT / "tools/debug/warp.lua"), "--script", str(ROOT / "tools/debug/packets.lua"),
               "--var", f"SCENE='{scene}'", "--frames", str(frame), "--shots", str(frame - 5), "--timeout", "900"]
        if name == "save_list":
            card = d / "titles.ps2"
            title = marker.fill("s2_0_490", *TITLE)
            rc = run_cmd([sys.executable, "-X", "utf8", str(ROOT / "tools/debug/save.py"), str(SAVE), str(card),
                          "--title", title, "--fill"], d / "save.log", 60)
            if rc:
                return rc
            cmd += ["--sav", str(card)]
        rc = run_cmd(cmd + [a for m in more for a in ("--var", m)], out / f"{name}.log", 3600)
        shots = sorted(d.glob("f*.png"))
        if shots:
            shutil.copy(shots[-1], out / f"{name}.png")
        return rc or not shots

    out.mkdir(parents=True, exist_ok=True)
    res = run_pool(a.names or [*RUNS, "view"], run, workers=6)
    bad = [n for n, r in res.items() if r != "ok"]
    print(f"{len(res)} runs -> {out}; failed: {bad or 'none'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
