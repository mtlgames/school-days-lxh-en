"""Read-only Codex translator dispatch for numbered batches. Resume by repeating the same range.

    python -X utf8 tools/translate.py 1 10

One independent process per translation or repair. Never writes script/. Check and merge with batches.py.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import re
import subprocess
import sys

import batches as b
from skill import SKILL


def read(path):
    return Path(path).read_text(encoding="utf-8")


def dispatch(prompt, dest):
    dest.parent.mkdir(exist_ok=True, parents=True)
    with dest.with_suffix(".log").open("wb") as log:
        subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/review_agent.py"), "codex",
                        "--out", str(dest)], input=prompt.encode("utf-8"), stderr=log, stdout=log, check=True)
    return read(dest)


def fit(entry, text):
    """Split only at spaces, balancing the two lines of an overlong page. Never edit words."""
    group = b.box(entry)
    if group in ("log", "icon", "speaker"):
        return text
    room, count = b.width_gate.BOXES[group]
    if count == 1:
        return text

    def wrap(page):
        if "[n]" in page or b.width_gate.px(page) <= room:
            return page
        cuts = [(abs(b.width_gate.px(page[:i]) - b.width_gate.px(page[i+1:])), i)
                for i, c in enumerate(page) if c == " "]
        if not cuts:
            return page
        _, at = min(cuts)
        return page[:at] + "[n]" + page[at+1:]

    try:
        return "[next]".join(wrap(page) for page in text.split("[next]"))
    except (ValueError, UnicodeError):
        return text


def translate(name, entries, terms, brief):
    source = b.read_tsv(b.TL / f"{name}.tsv")
    want = [r[0] for r in source]
    done = dict(b.read_out(name))
    for attempt in range(4):
        pending = []
        for i, row in enumerate(source, 1):
            key = row[0]
            errors = b.problems(entries[key], done[key], terms) if key in done else ["missing"]
            if errors:
                pending.append((i, row, errors))
        if not pending:
            break
        prompt = brief + "\nInput. The id is a temporary row number. Output ONLY number<TAB>English, one " \
                 "physical line per requested number. No fences, comments, file operations or tools.\n"
        for number, row, errors in pending:
            prompt += str(number) + "\t" + "\t".join(row[1:]) + "\n"
            if row[0] in done:
                prompt += "  Correct this draft: " + done[row[0]] + " (" + ", ".join(errors) + ")\n"
        raw = dispatch(prompt, b.TL / "drafts" / f"{name}-{attempt}.txt")
        expected = {i for i, _, _ in pending}
        seen = set()
        for line in raw.splitlines():
            m = re.fullmatch(r"(\d+)\.?[\t ]+(.+)", line)
            if not m or int(m[1]) not in expected:
                continue
            n = int(m[1])
            if n in seen:
                raise ValueError(f"{name}: duplicate row {n}")
            seen.add(n)
            key = want[n-1]
            done[key] = fit(entries[key], m[2].strip())
        if not seen:
            raise ValueError(f"{name}: no translations returned")
        (b.TL / f"{name}.out.tsv").write_text("".join(f"{k}\t{done[k]}\n" for k in want if k in done),
                                              encoding="utf-8", newline="\n")
    bad, _ = b.check_batch(name, entries, terms)
    print(name, bad or "OK", flush=True)
    return not bad


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("first", type=int)
    ap.add_argument("last", type=int)
    ap.add_argument("--jobs", type=int, default=4)
    args = ap.parse_args()
    brief = "You are the translator in a read-only inline dispatch. Do not use tools.\n" + "\n".join(
        read(b.ROOT / p) for p in ("docs/translator-brief.md", "glossary.md", "docs/style-reference.md", "docs/synopsis.md"))
    entries, terms = b.index(), b.glossary()

    def job(i):
        try:
            return translate(f"b{i:03d}", entries, terms, brief)
        except (ValueError, subprocess.CalledProcessError) as ex:
            print(i, ex, flush=True)
            return False

    with ThreadPoolExecutor(args.jobs) as pool:
        return int(not all(list(pool.map(job, range(args.first, args.last+1)))))


if __name__ == "__main__":
    sys.exit(main())
