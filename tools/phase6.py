"""Translation gate. Requires local work/review reports and fresh independent story verdicts.

Checks text, review coverage, title consistency and generated lettering. Installation in
the disc, movie timing, final artwork and screen coverage are phase 7 and 8 checks.
"""
import subprocess
import sys

import batches
import gfx
import gfx_cards
import gfx_credits
import gfx_opening
import script_text

ROOT = batches.ROOT
REPORTS = ROOT / "work/review"


def run(script, *args):
    subprocess.run([sys.executable, "-X", "utf8", f"tools/{script}.py", *args], cwd=ROOT, check=True)


def check_reviews():
    entries = batches.index()
    required = {k for k, e in entries.items() if "same" not in e and e["box"] != "icon"}
    seen = set()
    fixed = set()
    for f in REPORTS.glob("accepted_*.tsv"):
        fixed.update(k for k, text in batches.read_tsv(f) if text)
    for f in REPORTS.glob("*.txt.hashes"):
        name = f.name.split(".")[0]
        hashes = dict(batches.read_tsv(f))
        if name == "pilotnames":
            report = (REPORTS / "pilotnames.md").read_text(encoding="utf-8")
            if "No Critical, Important, or Minor issues" not in report:
                sys.exit("Check review of speakers and opening")
        else:
            if not f.with_name(name + ".sha256").exists():
                sys.exit(f"{name}: missing review stamp")
            rows = batches.read_tsv(f.with_name(name + ".review.tsv"))
            if rows[-1] != ["END"]:
                sys.exit(f"{name}: incomplete review")
            for severity, k, reason, proposal in rows[:-1]:
                if severity not in ("Minor", "Important", "Critical") or k not in hashes:
                    sys.exit(f"{name}: malformed review of {k}")
                if k in script_text.SPEAKER_FIX and "speaker" in reason.lower():
                    continue
                if severity != "Minor" and (k not in fixed or batches.digest(entries[k]["en"]) == hashes[k]):
                    sys.exit(f"{name}: unresolved {severity} {k}: {reason}")
        seen.update(hashes)
    if required != seen:
        sys.exit(f"Review coverage mismatch: {sorted(required ^ seen)[:12]}")
    menu = gfx_cards.menu()
    for e in entries.values():
        if e["box"] in ("title", "ending") and e["jp"] in menu and e["en"] and e["en"] != menu[e["jp"]]:
            sys.exit(f"{e['id']}: differs from the episode card")
    docs = script_text.load()
    text, _ = script_text.english(docs)
    if set(entries) - set(text) != {"23bfb0"}:
        sys.exit("English missing after resolving repeated entries")
    script_text.apply_elf(script_text.original_elf(), text)
    print(len(seen), "reviewed entries, all repeated text resolved")


def check_train_ad():
    # Shared by both archives. Check the decoded headline area through both dissolves.
    rows = batches.read_tsv(gfx.GFX / "opening.tsv")[1:]
    for i, (start, stop, *_, heading, body) in enumerate(rows):
        # Presentation times bracketing the first and last frames of the ad.
        if body != "@poster" or not (26.068778 < float(start) <= 26.110533
                                     and 26.861033 < float(stop) <= 26.902778):
            continue
        with gfx.Image.open(gfx.GFX / f"out/opening/op{i:02d}.png") as layer:
            # Top and bottom of the sloped headline, measured in the 640x448 frame.
            alpha = layer.getchannel("A")
            for x in range(261, 360):
                top = 259 - (x-261)//4
                if alpha.crop((x, top, x+1, top+24)).getextrema()[0] != 255:
                    sys.exit(f"train ad: uncovered lettering at x={x}")
            ink = layer.crop((261, 234, 360, 283)).convert("RGB")
            yellow = sum(n for n, (r, g, b) in ink.getcolors(ink.width * ink.height)
                         if r > 220 and g > 200 and b < 170)
            if heading == "Cheers to Sis!!" and yellow > 100:
                return
    sys.exit("missing English train ad at 00:26.50")


def graphics():
    import gfx_early
    import gfx_festival
    import gfx_late
    seen = set()
    for render, minimum in ((lambda: gfx.render("system"), 5), (gfx_cards.render, 71),
                            (gfx_early.render, 210), (gfx_festival.render, 253), (gfx_late.render, 202)):
        images = render()
        if len(images) < minimum or set(images) & seen:
            sys.exit(f"{render.__module__}: incomplete or duplicate artwork group")
        for name, image in images.items():
            with gfx.Image.open(gfx.ORIG / f"{name}.png") as src:
                if src.size != image.size or src.convert("RGBA").tobytes() == image.convert("RGBA").tobytes():
                    sys.exit(f"{name}: resized or unchanged")
        seen.update(images)
    layers = gfx_opening.render()
    if gfx_credits.render() != 6 or layers != 23:
        sys.exit("missing movie plates")
    check_train_ad()
    print(len(seen), "English textures, six credit rolls and", layers, "movie layers")


if __name__ == "__main__":
    run("batches", "lint")
    run("width_gate")
    check_reviews()
    run("story_review", "--check")
    graphics()
