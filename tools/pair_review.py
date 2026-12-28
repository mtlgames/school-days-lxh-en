"""Independent read-only bilingual reviews of batches FIRST through LAST (inclusive).

    python -X utf8 tools/pair_review.py 1 12

Writes work/review/bNNN.txt, .txt.hashes and .review.tsv. A changed pairs file needs fresh review.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
from pathlib import Path
import sys

import batches as b
from translate import dispatch, read

OUT = b.ROOT / "work/review"


def review(group):
    names = [f"b{i:03d}" for i in group]
    stem = names[0]
    pairs = OUT / f"{stem}.txt"
    report = OUT / f"{stem}.review.tsv"
    stamp = OUT / f"{stem}.sha256"
    b.pairs(names, pairs)
    prompt = "Independent game translation review. All inputs inline. Do not use tools.\n"
    for p in ["docs/reviewer-brief.md", "glossary.md", "docs/style-reference.md", "docs/synopsis.md"]:
        prompt += read(b.ROOT / p) + "\n"
    prompt += ("Return only plain TSV lines, no header, fences or summaries. For issues use exactly four fields: "
               "Critical/Important/Minor, exact id, concise reason, full proposed English replacement. Preserve "
               "the number of [next] breaks. End with a line containing only END even when there are no issues.\n")
    prompt += read(pairs)
    checksum = hashlib.sha256(prompt.encode()).hexdigest()
    if stamp.exists() and read(stamp) == checksum and report.exists():
        return True
    result = dispatch(prompt, report).strip().splitlines()
    ids = {r[0] for n in names for r in b.read_tsv(b.TL / f"{n}.tsv")}
    rows = [line.split("\t") for line in result[:-1] if line.strip()]
    if not result or result[-1] != "END" or any(len(r) != 4 or r[0] not in ("Critical", "Important", "Minor")
                                                or r[1] not in ids for r in rows):
        print(stem, "check review format", flush=True)
        return False
    stamp.write_text(checksum, encoding="utf-8")
    print(stem, len(rows), "findings", flush=True)
    return True


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("first", type=int)
    ap.add_argument("last", type=int)
    ap.add_argument("--jobs", type=int, default=2)
    args = ap.parse_args()
    groups = [range(i, min(i+3, args.last+1)) for i in range(args.first, args.last+1, 3)]
    for group in groups:
        for i in group:
            name = f"b{i:03d}"
            if [r[0] for r in b.read_out(name)] != [r[0] for r in b.read_tsv(b.TL / f"{name}.tsv")]:
                sys.exit(f"{name}: missing or unmatched translation rows")
    with ThreadPoolExecutor(args.jobs) as pool:
        sys.exit(int(not all(list(pool.map(review, groups)))))
