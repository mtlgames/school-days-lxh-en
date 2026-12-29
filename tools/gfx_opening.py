"""Frame-exact English lettering for sdop and staffroll_01. Output is transparent layers for the video pass.

gfx/opening.tsv, one row per piece of lettering, later rows drawn over earlier ones:
  w h      size of the card
  style    plate, poster, bubble or box@DEG (turned DEG clockwise)
  clip     left edge the card never crosses (the notebook's blue margin)
  hole     "x,y x,y ...@frame:dx ...": a polygon of the frame left uncovered (the phone over the notebook)
  keys     "frame:x,y[,alpha[,degrees]] ...": top left of the card at decoded frames, linear between keys.
           The row shows from its first key's frame to its last, both included."""
from PIL import Image, ImageDraw, ImageFilter
import gfx

W, H = 640, 448


def poster(w, h, ink, heading):
    """Match the yellow headline and rising baseline of the overhead train ad."""
    rise = 25
    band = Image.new("RGBA", (w, h-rise), "#56778f")
    draw = ImageDraw.Draw(band)
    draw.polygon([(0, 0), (w//3, 0), (w//5, band.height), (0, band.height)], "#8fa7bb")
    draw.polygon([(w, 0), (w, band.height), (w*2//3, band.height)], "#3f5b72")
    letters = Image.new("RGBA", band.size)
    gfx.label(letters, (3, 0, w-6, band.height), "-", ink, 18, heading)
    outline = letters.getchannel("A").filter(ImageFilter.MaxFilter(5))
    band.paste("#292832", (0, 0, *band.size), outline)
    band.alpha_composite(letters)
    return band.transform((w, h), Image.Transform.AFFINE, (1, 0, 0, rise/w, 1, -rise),
                          Image.Resampling.BICUBIC)


def plate(w, h, accent, heading, body):
    """Lined notebook with the original profile color and a separate large name line."""
    im = Image.new("RGBA", (w, h), "#faf9f4")
    draw = ImageDraw.Draw(im)
    head = min(70, h//3)
    draw.rectangle((0, 0, w, head-1), "#" + accent)
    size = min(34, max(17, int(1.65*(w-26)/len(heading))))
    gfx.label(im, (12, 0, w-24, head), "-", "ffffff", size, heading)
    lines = body.split("|")
    step = min(38, (h-head)//len(lines))
    size = min(step-4, 23, max(14, int((w-28)*1.9/max(map(len, lines)))))
    for i, line in enumerate(lines):
        y = head + (h-head-step*len(lines))//2 + step*i
        draw.line((6, y+step-1, w-6, y+step-1), "#c2d3dd")
        gfx.label(im, (12, y, w-24, step), "-", "172d42", size, line)
    return im


def card(w, h, body, radius):
    """A speech bubble or phone prompt: white, outlined, centred lines."""
    im = Image.new("RGBA", (w, h))
    draw = ImageDraw.Draw(im)
    draw.rounded_rectangle((0, 0, w-1, h-1), radius, "#fbfcfd", "#292832", 2)
    lines = body.split("|")
    step = min(34, (h-8)//len(lines))
    pad = max(4, radius//3)
    size = min(step-2, 24, max(11, int((w-2*pad)*1.9/max(map(len, lines)))))
    for i, line in enumerate(lines):
        gfx.label(im, (pad, (h-step*len(lines))//2 + step*i, w-2*pad, step), "-", "141414", size, line)
    return im


def softkey(w, h, body):
    """A cyan phone softkey button matching Sekai's flip-phone UI."""
    im = Image.new("RGBA", (w, h))
    draw = ImageDraw.Draw(im)
    draw.rounded_rectangle((0, 0, w - 1, h - 1), 3, "#0d8cd2", "#6ee0ff", 1)
    gfx.label(im, (2, 1, w - 4, h - 2), "-", "ffffff", min(11, h - 4), body)
    return im


def keyframes(text, base):
    """[(frame, x, y, alpha, degrees)] of a keys cell."""
    out = []
    for key in text.split():
        frame, values = key.split(":")
        values = [float(v) for v in values.split(",")]
        out.append((int(frame), *values, *(1.0, base)[len(values) - 2:]))
    assert all(a[0] < b[0] for a, b in zip(out, out[1:])), text
    return out


def between(keys, f):
    """The values of keys (frame first) at frame f, held before the first and after the last."""
    if f <= keys[0][0]:
        return keys[0][1:]
    for a, b in zip(keys, keys[1:]):
        if f <= b[0]:
            t = (f - a[0]) / (b[0] - a[0])
            return tuple(p + (q - p)*t for p, q in zip(a[1:], b[1:]))
    return keys[-1][1:]


def rows():
    """The rows of opening.tsv, their art drawn."""
    out = []
    for row in (gfx.GFX / "opening.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        w, h, style, accent, heading, body, clip, hole, keys = row.split("\t")
        w, h = int(w), int(h)
        style, _, degrees = style.partition("@")
        if style == "poster":
            art = poster(w, h, accent, heading)
        elif style == "plate":
            art = plate(w, h, accent, heading, body)
        elif style == "softkey":
            art = softkey(w, h, body)
        else:
            art = card(w, h, body, {"bubble": min(w, h)//3, "box": 4}[style])
        if hole != "-":
            points, _, moves = hole.partition("@")
            points = [tuple(map(int, p.split(","))) for p in points.split()]
            moves = [(int(f), float(dx)) for f, dx in (m.split(":") for m in moves.split())]
            hole = points, moves
        out.append((art, keyframes(keys, float(degrees or 0)), int(clip), None if hole == "-" else hole))
    return out


def layers(table, f):
    """[(RGBA, x, y)] of the lettering on frame f."""
    out = []
    for art, keys, clip, hole in table:
        if not keys[0][0] <= f <= keys[-1][0]:
            continue
        x, y, alpha, degrees = between(keys, f)
        im = art
        if degrees:
            im = art.rotate(-degrees, Image.Resampling.BICUBIC, expand=True)
            x, y = x - (im.width - art.width)/2, y - (im.height - art.height)/2
        x, y = round(x), round(y)
        sheet = Image.new("RGBA", (W, H))
        sheet.paste(im, (x, y))
        mask = sheet.getchannel("A").point(lambda a: round(a*alpha))
        if clip:
            mask.paste(0, (0, 0, clip, H))
        if hole:
            dx, = between(hole[1], f)
            ImageDraw.Draw(mask).polygon([(px + dx, py) for px, py in hole[0]], fill=0)
        sheet.putalpha(mask)
        out.append((sheet, 0, 0))
    return out


def render():
    dest = gfx.GFX / "out/opening"
    dest.mkdir(parents=True, exist_ok=True)
    table = rows()
    for i, (art, *_) in enumerate(table):
        art.save(dest / f"op{i:02d}.png")
    # The moving staffroll_01 heading covers the Japanese line, clipping at the frame boundaries.
    im = Image.new("RGBA", (200, 34), "#172d42")
    gfx.label(im, (0, 0, 200, 34), "-", "ffffff", 24, "Staff Credits")
    im.save(dest / "staffroll_01.png")
    return len(table) + 1


if __name__ == "__main__":
    print(render(), "movie layers")
