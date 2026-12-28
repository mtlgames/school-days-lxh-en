"""Regenerate current story files, review selected chapters with Codex, record verdicts.

    python -X utf8 tools/story_review.py 1 2 3
    python -X utf8 tools/story_review.py --check
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys

import batches as b
from translate import read, dispatch

STORY = Path("work/qa/story")
MANIFEST = STORY / "manifest.tsv"
CHAPTERS = STORY / "chapters"
VERDICTS = STORY / "verdicts"


def gate(*cmd):
    subprocess.run([sys.executable, "-X", "utf8", "tools/skill.py", "qa_gate.py", *cmd], check=True)


def init():
    if b.chapters(b.ROOT / "docs/synopsis.md", CHAPTERS):
        sys.exit("chapter coverage failed")
    gate("init", MANIFEST, CHAPTERS, "--glob", "*.txt")


def review(path):
    prompt = "\n".join(read(p) for p in ("docs/story-reviewer-brief.md", "glossary.md",
                                        "docs/style-reference.md", "docs/synopsis.md", path))
    out = STORY / "reports" / f"{path.stem}.md"
    if out.exists() and out.stat().st_size:
        previous = read(out)
        history = STORY / "previous"
        history.mkdir(exist_ok=True)
        (history / f"{path.stem}-{out.stat().st_mtime_ns}.md").write_text(previous, encoding="utf-8")
        prompt += ("\nRe-review after corrections. Check the entire revised chapter for continuity and verify "
                   "the earlier Critical and Important points below. Avoid reopening optional style choices. "
                   "Previously listed Minor notes are tracked separately.\n" + previous)
    dispatch(prompt, out)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("numbers", type=int, nargs="*")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    init()
    chosen = [next(CHAPTERS.glob(f"{n:02d}_*.txt")) for n in args.numbers]
    with ThreadPoolExecutor(3) as pool:
        for report in pool.map(review, chosen):
            gate("verdict", report, VERDICTS / f"{report.stem}.tsv", "--polish", "docs/polish.md")
    if args.check:
        gate("check", MANIFEST, VERDICTS)
    else:
        gate("todo", MANIFEST, VERDICTS, "--size", "1")
