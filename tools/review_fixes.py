"""Prepare checked fixes from accepted individual bilingual review reports, after reading them.

    python -X utf8 tools/review_fixes.py FIRST LAST [--merge]

Use work/review/edits.tsv for hand revisions (id TAB full translation). Include only
reviewed batches. Refuses to overwrite later edits or merge an incomplete review.
"""
import argparse
import sys
import batches as b
from gfx_cards import menu
from pair_review import OUT
from translate import fit


def prepare(first, last, merge):
    entries, terms, titles = b.index(), b.glossary(), menu()
    edits = OUT / "edits.tsv"
    manual = dict(b.read_tsv(edits)) if edits.exists() else {}
    bad, drafts, fixes, notes = [], {}, {}, []
    for i in range(first, last+1):
        name = f"b{i:03d}"
        problems, rows = b.check_batch(name, entries, terms)
        bad.extend(problems)
        drafts.update(rows)
    covered = set()
    for stamp in sorted(OUT.glob("b*.sha256")):
        name = stamp.stem
        hashes = dict(b.read_tsv(OUT / f"{name}.txt.hashes"))
        if not hashes.keys() & drafts.keys():
            continue
        if not hashes.keys() <= drafts.keys():
            sys.exit(f"include all of {name}'s review")
        covered.update(hashes)
        for k, h in hashes.items():
            if b.digest(drafts[k]) != h:
                bad.append(f"{name} {k}: draft changed, re-review")
        report = b.read_tsv(OUT / f"{name}.review.tsv")
        assert report[-1] == ["END"]
        for level, k, reason, proposed in report[:-1]:
            assert k in hashes
            if level == "Minor":
                notes.append(f"- [ ] {k} - {reason}")
            else:
                assert level in ("Important", "Critical")
                fixes[k] = fit(entries[k], proposed)
    if covered != drafts.keys():
        sys.exit(f"{len(drafts.keys()-covered)} entries lack review")
    for k, draft in drafts.items():
        e = entries[k]
        if e["box"] in ("title", "ending") and e["jp"] in titles:
            fixes[k] = titles[e["jp"]]
        if k in manual:
            fixes[k] = fit(e, manual[k])
        if e["en"] and e["en"] not in (draft, fixes.get(k)):
            bad.append(f"{k}: later edit, check manually")
    fixes = {k: v for k, v in fixes.items() if drafts[k] != v}
    if bad:
        sys.exit("\n".join(bad))
    file = OUT / f"accepted_{first:03d}-{last:03d}.tsv"
    file.write_text("".join(f"{k}\t{v}\n" for k, v in fixes.items()), encoding="utf-8", newline="\n")
    if b.main(["fix", str(file), "--dry", "--since", "none"]):
        return 1
    print(len(drafts), "reviewed,", len(fixes), "corrections,", len(notes), "polish notes")
    if merge:
        # Batch hashes and later edits checked above, including review groups spanning three batches.
        b.merge(drafts | fixes, True)
        polish = b.ROOT / "docs/polish.md"
        old = polish.read_text(encoding="utf-8") if polish.exists() else "# Dialogue polish\n\n"
        with polish.open("a" if polish.exists() else "w", encoding="utf-8", newline="\n") as f:
            if not polish.stat().st_size:
                f.write(old)
            for note in notes:
                if note[5:] not in old:
                    f.write(note + "\n")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("first", type=int)
    ap.add_argument("last", type=int)
    ap.add_argument("--merge", action="store_true")
    args = ap.parse_args()
    sys.exit(prepare(args.first, args.last, args.merge))
