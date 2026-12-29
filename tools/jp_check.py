"""Japanese left in the built ELF and in every built script (the skill's jp_left.py on each).

  python -X utf8 tools/jp_check.py [build/schooldays_en.iso]

Known and kept: elf.UNUSED (never shown), the save's title in the console browser (elf.TEXT "icon"), and NOISE.
Only the ELF is compared with the original (--orig): English moves the strings of a script, and --orig would
drop any Japanese after the first moved byte."""
import contextlib
import io
import sys
import tempfile
from pathlib import Path

import disc
import elf
import engine
import script_text
from skill import SKILL

sys.path.append(SKILL + "/scripts")
import jp_left  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
NOISE = [0x5FA00, 0x144FD8]  # ELF file offsets that only look like Japanese: MIPS code, a rising u16 table


def scan(tmp, name, data, orig=None, known=()):
    """jp_left's report on data ("" when clean). With orig, only bytes left unchanged count."""
    built = tmp / f"{name}.built"
    built.write_bytes(data)
    args = [str(built), "--sjis"]
    if orig is not None:
        (tmp / f"{name}.orig").write_bytes(orig)
        args += ["--orig", str(tmp / f"{name}.orig")]
    if known:
        (tmp / f"{name}.known").write_text("".join(f"{i:x}\n" for i in known), encoding="ascii")
        args += ["--known", str(tmp / f"{name}.known")]
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = jp_left.main(args)
    return f"{name}: jp_left exit {code}\n{out.getvalue()}" if code else ""


def main(iso):
    skip = [(lo, hi) for lo, hi, *_ in elf.UNUSED] + [(lo, hi) for lo, hi, box in elf.TEXT if box == "icon"]
    known = [a - elf.BASE for lo, hi in skip for a in range(lo, hi)] + NOISE
    bad, scripts = [], 0
    with disc.ISO.open("rb") as a, open(iso, "rb") as b, tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        old, new = disc.files(a), disc.files(b)
        bad.append(scan(tmp, engine.ELF, disc.read(b, *new[engine.ELF]), disc.read(a, *old[engine.ELF]), known))
        for arc in script_text.LAYERS.values():
            for name, off, n in disc.afs(b, new[arc][0]):
                scripts += 1
                bad.append(scan(tmp, f"{arc}_{name}", disc.unlzss(disc.read(b, new[arc][0], n, off))))
    bad = [r for r in bad if r]
    for report in bad[:20]:
        print(report)
    print(f"jp_check: the ELF and {scripts} scripts, {len(bad)} with Japanese left")
    return bool(bad) or not scripts


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else ROOT / "build/schooldays_en.iso"))
