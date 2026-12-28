"""Print decompiled functions of work/ghidra/all.c (written by DumpC.java), or who calls them.

  python -X utf8 tools/ghidra/fn.py 00142070 0012a378     the C of these functions
  python -X utf8 tools/ghidra/fn.py -c 00109d18           callers, with the calling lines
"""
import re
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "work/ghidra/all.c"


def functions():
    parts = re.split(r"^// ==== ([0-9a-f]{8})\n", SRC.read_text(encoding="utf-8"), flags=re.M)
    return dict(zip(parts[1::2], parts[2::2]))


def main(args):
    fns, callers = functions(), args[:1] == ["-c"]
    for a in args[callers:]:
        if not callers:
            print(f"// ==== {a}\n{fns[a].strip()}\n")
            continue
        for at, body in fns.items():
            hits = [s.strip() for s in body.splitlines() if f"FUN_{a}" in s and not re.match(r"\w.*\)$", s)]
            if hits:
                print(at, *hits, sep="\n    ")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) if len(sys.argv) > 1 else __doc__)
