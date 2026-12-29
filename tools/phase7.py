"""Insert, fit, check: the translation gate (lint with control codes, widths, reviews, artwork), every test, the
build with the redrawn stills and movies, no other write to the disc, no Japanese left in the ELF or the changed
scripts, the movies' packet times, polish notes resolved, a boot."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

for step in ("phase6", "check", "build", "writes", "jp_check", "stamps", "smoke build/schooldays_en.iso"):
    name, *args = step.split()
    print(f"== {step}", flush=True)
    subprocess.run([sys.executable, "-X", "utf8", f"tools/{name}.py", *args], cwd=ROOT, check=True)
left = (ROOT / "docs/polish.md").read_text(encoding="utf-8").count("- [ ]")
if left:
    sys.exit(f"docs/polish.md: {left} notes open")
print("phase 7 OK")
