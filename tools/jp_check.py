"""Japanese left in the built ELF and in the scripts the build changed (the skill's jp_left.py on each).

  python -X utf8 tools/jp_check.py [build/schooldays_en.iso]

Known and kept: elf.UNUSED (never shown), the save's title in the console browser (elf.TEXT "icon"), and NOISE."""
import subprocess
import sys
import tempfile
from pathlib import Path

import disc
import elf
import engine
import script_text
from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
NOISE = [0x5FA00, 0x144FD8]  # ELF file offsets that only look like Japanese: MIPS code, a rising u16 table


def scan(tmp, name, old, new, known):
    """jp_left's report on new (bytes of old left unchanged), "" when clean."""
    for suffix, data in (("orig", old), ("built", new)):
        (tmp / f"{name}.{suffix}").write_bytes(data)
    (tmp / f"{name}.known").write_text("".join(f"{i:x}\n" for i in known), encoding="ascii")
    run = subprocess.run([sys.executable, "-X", "utf8", SKILL + "/scripts/jp_left.py", str(tmp / f"{name}.built"),
                          "--orig", str(tmp / f"{name}.orig"), "--sjis", "--known", str(tmp / f"{name}.known")],
                         capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL)
    if run.returncode:
        return f"{name}: jp_left exit {run.returncode}\n{run.stdout}{run.stderr}"
    return ""


def main(iso):
    skip = [(lo, hi) for lo, hi, *_ in elf.UNUSED] + [(lo, hi) for lo, hi, box in elf.TEXT if box == "icon"]
    known = [a - elf.BASE for lo, hi in skip for a in range(lo, hi)] + NOISE
    bad, scripts = [], 0
    with disc.ISO.open("rb") as a, open(iso, "rb") as b, tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        old, new = disc.files(a), disc.files(b)
        bad.append(scan(tmp, engine.ELF, disc.read(a, *old[engine.ELF]), disc.read(b, *new[engine.ELF]), known))
        for arc in script_text.LAYERS.values():
            was, now = disc.afs(a, old[arc][0]), disc.afs(b, new[arc][0])
            for (name, off, n), (_, off2, n2) in zip(was, now):
                x, y = disc.read(a, old[arc][0], n, off), disc.read(b, new[arc][0], n2, off2)
                if x != y:
                    scripts += 1
                    bad.append(scan(tmp, f"{arc}_{name}", disc.unlzss(x), disc.unlzss(y), []))
    bad = [r for r in bad if r]
    for report in bad[:20]:
        print(report)
    print(f"jp_check: the ELF and {scripts} changed scripts, {len(bad)} with Japanese left")
    return bool(bad) or not scripts


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else ROOT / "build/schooldays_en.iso"))
