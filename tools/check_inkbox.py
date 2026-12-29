"""Verify centring of every choice box, Yes/No prompt, dialog box, ending list, and music list using inkbox.py.

  python -X utf8 tools/check_inkbox.py

Requires the tour shots under work/qa/cover/tour/ (produced by tools/tour.py). Exits non-zero on any failure."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

INKBOX = str(Path(SKILL) / "scripts/inkbox.py")
COVER = ROOT / "work/qa/cover/tour"

CHECKS = [
    ("dialog body", COVER / "menu_dialogs/b000/t023ba40.png", ["80,165,480,90"],
     ["--ink", "255,255,255", "--diff", "80", "--tol", "3"]),
    ("dialog Yes/No", COVER / "menu_dialogs/b000/t023ba40.png", ["80,270,480,36"],
     ["--ink", "0,0,0", "--diff", "40", "--tol", "3"]),
    ("choice 2-opt", COVER / "menu_choices__choice/choice.png", ["0,380,320,60", "320,380,320,60"],
     ["--bg", "0,0,0", "--diff", "40", "--tol", "3"]),
    ("choice 1-opt", COVER / "menu_choices__choice1/choice1.png", ["0,380,640,60"],
     ["--bg", "0,0,0", "--diff", "40", "--tol", "3"]),
    ("choice 2-opt widest", COVER / "menu_choices__choice2_widest/choice2_widest.png",
     ["0,380,320,60", "320,380,320,60"], ["--bg", "0,0,0", "--diff", "40", "--tol", "3"]),
    ("endlist rows & pct", COVER / "menu_endlist__endlist/endlist.png", ["40,34,512,34", "0,408,640,42"],
     ["--ink", "0,0,0", "--diff", "30", "--tol", "3"]),
    ("music list", COVER / "menu_music__music/music.png", ["40,170,512,36", "40,408,512,36"],
     ["--ink", "0,0,0", "--diff", "30", "--tol", "3"]),
    ("music playing", COVER / "menu_music__music_play/music_play.png", ["40,32,512,45"],
     ["--ink", "0,0,0", "--diff", "30", "--tol", "3"]),
]


def main():
    bad = 0
    for label, shot, rects, opts in CHECKS:
        if not shot.exists():
            print(f"MISSING: {label}: {shot}")
            bad += 1
            continue
        r = subprocess.run([sys.executable, "-X", "utf8", INKBOX, str(shot), *rects, *opts],
                           cwd=ROOT, capture_output=True, text=True)
        status = "OK" if r.returncode == 0 else "FAIL"
        print(f"[{status}] {label}: " + " | ".join(r.stdout.strip().splitlines()))
        if r.returncode:
            bad += 1
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
