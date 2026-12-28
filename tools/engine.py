"""The code changes of the English build: src/text.asm into the ELF, the letters into the font (docs/re/font.md).

  python -X utf8 tools/engine.py     assemble on the original ELF, list the bytes that change by range"""
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import disc  # noqa: E402
import elf  # noqa: E402
import font  # noqa: E402

ELF, FONT = "SLPM_670.15", "GAKU_M.FNT"
SOURCE = ROOT / "src/text.asm"
WORK = ROOT / "work/asm"


def original(name):
    with open(disc.ISO, "rb") as f:
        return disc.read(f, *disc.files(f)[name])


def patch_elf(x):
    """The ELF with src/text.asm assembled in. Fails on any armips warning."""
    names = {"INPUT": "in.elf", "OUTPUT": "out.elf", "WIDTHFILE": "widths.bin"}
    WORK.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:  # of its own: the tests may run beside a build
        d = Path(tmp)
        (d / names["INPUT"]).write_bytes(x)
        (d / names["WIDTHFILE"]).write_bytes(font.widths())
        cmd = [str(ROOT / "tools/armips/armips"), str(SOURCE), "-root", tmp, "-erroronwarning", "-sym", "text.sym"]
        for name, file in names.items():
            cmd += ["-strequ", name, file]
        run = subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL)
        if run.returncode or not (d / names["OUTPUT"]).exists():
            raise SystemExit(f"engine: armips failed\n{run.stdout}{run.stderr}")
        (WORK / "text.sym").write_bytes((d / "text.sym").read_bytes())
        return (d / names["OUTPUT"]).read_bytes()


def main():
    x = original(ELF)
    new = patch_elf(x)
    assert len(new) == len(x)
    at = [i for i in range(0, len(x), 4) if x[i:i + 4] != new[i:i + 4]]
    runs = []
    for i in at:
        if runs and i - runs[-1][1] <= 16:
            runs[-1][1] = i
        else:
            runs.append([i, i])
    for a, b in runs:
        print(f"{a + elf.BASE:x}-{b + elf.BASE + 4:x}", *(f"{struct.unpack_from('<I', new, i)[0]:08x}"
                                                         for i in range(a, min(b + 4, a + 32), 4)))
    print(len(at), "words changed")


if __name__ == "__main__":
    main()
