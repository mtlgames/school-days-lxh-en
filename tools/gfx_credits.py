"""Produce the six scrolling credit strips. Each corresponds to two movie indices (821 on MV, rest MV2).
The assembler can scroll a 640x352 window from y=0 to strip.height-352 over the original frame count.
"""
from PIL import Image, ImageDraw, ImageFont
import gfx


def rows(variant):
    lines = (gfx.GFX / "credits.tsv").read_text(encoding="utf-8").splitlines()[1:]
    insert = False
    for line in lines:
        role, credit = line.format(**variant).split("\t")
        if role == "INSERT SONG":
            insert = True
        if role == "All School Days Staff":
            insert = False
        if insert and variant["entries"] == "372,821":
            continue
        if credit == "-":
            yield [(30, 580, role)]
        else:
            for i, person in enumerate(credit.split(" / ")):
                if len(person) > 28:
                    yield [(30, 580, person)]
                else:
                    yield [(24, 287, role if i == 0 else ""), (326, 290, person)]
        yield []


def render():
    dest = gfx.GFX / "out/credits"
    dest.mkdir(parents=True, exist_ok=True)
    lines = (gfx.GFX / "endings.tsv").read_text(encoding="utf-8").splitlines()
    for line in lines[1:]:
        variant = dict(zip(lines[0].split("\t"), line.split("\t"), strict=True))
        layout = list(rows(variant))
        im = Image.new("RGBA", (640, 704 + 32 * len(layout)), "black")
        draw = ImageDraw.Draw(im)
        for n, row in enumerate(layout):
            baseline = 352 + n * 32 + 24
            for x, w, text in row:
                if text:
                    size = 22 if w < 300 else 24
                    fnt = ImageFont.truetype(gfx.font.TTF, size)
                    while size > 12 and draw.textlength(text, font=fnt) > w - 4:
                        size -= 1
                        fnt = ImageFont.truetype(gfx.font.TTF, size)
                    draw.text((x + w // 2, baseline), text, fill="#ffffff", font=fnt, anchor="ms")
        im.convert("RGB").save(dest / (variant["entries"].split(",")[0] + ".png"))
    return len(lines)-1


if __name__ == "__main__":
    print(render(), "credit strips")
