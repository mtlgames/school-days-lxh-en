"""The debug-tool check: every scene of scenes.tsv from a cold boot, the edited saves load, the string viewer shows
one string of each kind.

  python -X utf8 tools/debug/regen.py [ISO] [--out DIR] [--jobs N] [--resume]    (default: the original disc, work/states)

The base save is written by the game itself on first use, then edited by save.py."""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

sys.path.append(str(Path(SKILL) / "scripts"))
import scene_states  # noqa: E402

ORIGINAL = "rom/School Days LxH (Japan).iso"
WARP = "tools/debug/warp.lua"
SAVES = ROOT / "work/saves"
LONGEST = "最終話｢そしてファーストキスから始まる｣"  # the longest chapter title (op 55)
# start through the logos and the opening movie, start menu, LOAD, slot 1, yes
LOAD = "1500 -;8 start;300 -;8 start;150 -;8 down;60 -;8 circle;400 -;8 circle;200 -;8 left;40 -;8 circle;700 -"
LOADED = "0x24eb6c=0x01"  # script number: 0 until the save is in
VIEW = ["23ba40", "23c658", "s1_5_10", "s1_5_361", "s2_1_10", "s2_1_128"]  # dialog lines, backlog, choice, subtitles


def run(*args):
    return subprocess.run([sys.executable, "-X", "utf8", *map(str, args)], cwd=ROOT, stdin=subprocess.DEVNULL).returncode


def emu_run(rom, out, *args, _run=scene_states.emu_run):
    Path(out, "memcard1.ps2").unlink(missing_ok=True)  # PCSX2 goes on with the last run's card: no format dialog then
    # emu.py's 300 s default kills cold boots when other projects load the machine
    return _run(rom, out, *args, "--timeout", "900")


def base_save(iso):
    base = SAVES / "base.ps2"
    if not base.exists():
        out = ROOT / "work/qa/base_save"
        rc, text = emu_run(iso, out, "--script", WARP, "--var", "SCENE='save_used'", "--frames", "2900")
        if rc:
            sys.exit(f"regen: the run that writes the base save failed\n{text}")
        SAVES.mkdir(parents=True, exist_ok=True)
        shutil.copy(out / "memcard1.ps2", base)
    return base


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("iso", nargs="?", default=ORIGINAL)
    ap.add_argument("--jobs", default="6")
    ap.add_argument("--resume", action="store_true", help="skip scenes already proven with this ISO and warp.lua")
    ap.add_argument("--out", default="work/states", help="for another build's states, so the original's stay")
    a = ap.parse_args()
    if run("tools/debug/save.py", base_save(a.iso), SAVES / "stress_full.ps2", "--title", LONGEST, "--fill", "--endings"):
        return 1
    scene_states.emu_run = emu_run
    bad = scene_states.main(["regen", "tools/debug/scenes.tsv", "--rom", a.iso, "--warp", WARP, "--out", a.out,
                             "--jobs", a.jobs, "--sav-cases", "work/saves/stress_*.ps2", "--sav-route", LOAD,
                             "--sav-flag", LOADED, *(["--resume"] if a.resume else [])])
    return run("tools/debug/viewer.py", "--iso", a.iso, "--out", f"{a.out}/_view", *VIEW) or bad


if __name__ == "__main__":
    sys.exit(main())
