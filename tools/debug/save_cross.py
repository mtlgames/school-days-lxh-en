"""Saves work between the Japanese game and a build whose scripts have other lengths (docs/re/script.md "Save map").

  python -X utf8 tools/debug/save_cross.py [--iso build/marker.iso]

Two places, the first script (like nearly all it saves its first instruction) and the end of chapter 1 (the only save
point behind a text): each is saved in both games, where the position on the card must be the same, and loaded in the
other one, where the script must go on at the same instruction. Exit 1 if not. Shots after loading:
work/qa/save_cross/*.png."""
import argparse
import re
import shutil
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools/debug")]
import disc  # noqa: E402
import save  # noqa: E402
import scn  # noqa: E402
import viewer  # noqa: E402
from pool import run_cmd, run_pool  # noqa: E402

OUT = ROOT / "work/qa/save_cross"
BASE = ROOT / "work/saves/base.ps2"  # saved by the original in the first script: tools/debug/regen.py
# place: (layer, script, warp scene, presses to save over slot 1, frames)
PLACES = {"start": (1, 1, "s1_1", "900 square 60 circle 300 circle 300 left circle 500", 2700),
          "chapter": (1, 903, "s1_903", "400 circle 350 circle 300 left circle 300", 1800)}
LOAD = "150 start 100 down circle 400 circle 200 left circle 700"


def position(card):
    """(script, offset in its file) that slot 1 of a card holds."""
    data = save.Card(card).read(save.FILE)
    at, = struct.unpack_from("<I", data, save.SLOTS + 0xC)
    return struct.unpack_from("<I", data, save.SLOTS + save.SCRIPT)[0], at + 0x8080 & 0xFFFFFFFF


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--iso", default="build/marker.iso")
    isos = {"jp": str(disc.ISO), "en": ap.parse_args().iso}
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)

    def emu(name, iso, card, scene, after, frames):
        d = OUT / name
        d.mkdir()
        cmd = [sys.executable, "-X", "utf8", str(ROOT / "tools/skill.py"), "emu.py", iso, "--out", str(d), "--sav",
               str(card), "--script", str(ROOT / "tools/debug/warp.lua"), "--script",
               str(ROOT / "tools/debug/position.lua"), "--var", f"SCENE='{scene}'", "--var", f"AFTER='{after}'",
               "--frames", str(frames), "--shots", str(frames - 5), "--timeout", "900"]
        rc = run_cmd(cmd, OUT / f"{name}.log", 3600)
        for shot in d.glob("f*.png"):
            shutil.copy(shot, OUT / f"{name}.png")
        return rc

    def saves(key):
        place, game = key
        return emu(f"save_{place}_{game}", isos[game], BASE, *PLACES[place][2:])

    def loads(key):  # what the other game saved
        place, game = key
        other = "jp" if game == "en" else "en"
        return emu(f"load_{place}_{game}", isos[game], OUT / f"save_{place}_{other}/memcard1.ps2", "mode_1", LOAD, 2300)

    keys = [(p, g) for p in PLACES for g in isos]
    bad = [f"{what} {k}: {r}" for what, job in (("save", saves), ("load", loads))
           for k, r in run_pool(keys, job, workers=4).items() if r != "ok"]
    there = {(la, num): None for la, num, *_ in PLACES.values()}
    old, new = viewer.built(isos["jp"], there), viewer.built(isos["en"], there)
    for place, (layer, num, *_) in PLACES.items():
        jp, en = (position(OUT / f"save_{place}_{g}/memcard1.ps2") for g in isos)
        starts = [[p for p, _, _ in scn.parse(x[layer, num])[0]] for x in (old, new)]
        if jp != en or jp[0] != num or jp[1] not in starts[0]:
            bad.append(f"{place}: the cards hold {jp} and {en}")
            continue
        want = dict(zip(isos, (jp[1], starts[1][starts[0].index(jp[1])])))
        for game in isos:
            log = (OUT / f"load_{place}_{game}/log.txt").read_text(encoding="utf-8", errors="replace")
            got = [int(m[2], 16) for m in re.finditer(r"SLOT script (\d+) at ([0-9a-f]+)", log) if int(m[1]) == num]
            print(f"{place}: on the card {jp[1]:x}, loaded in {game} at {[f'{g:x}' for g in got]}, want {want[game]:x}")
            if want[game] not in got[:1]:
                bad.append(f"{place}: {game} went on elsewhere")
    print("\n".join(bad) or "saves work both ways")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
