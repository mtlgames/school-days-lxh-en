"""Time-coded English lettering for sdop and staffroll_01. Output is transparent layers for the video pass."""
from PIL import Image, ImageDraw, ImageFilter
import gfx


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
    head = min(70, h if body == "-" else h//3)
    draw.rectangle((0, 0, w, head-1), "#" + accent)
    size = min(34, max(17, int(1.65*(w-26)/len(heading))))
    gfx.label(im, (12, 0, w-24, head), "-", "ffffff", size, heading)
    if body != "-":
        lines = body.split("|")
        step = min(38, (h-head)//len(lines))
        for i, line in enumerate(lines):
            y = head + (h-head-step*len(lines))//2 + step*i
            draw.line((6, y+step-1, w-6, y+step-1), "#c2d3dd")
            size = min(step-4, 23, max(14, int((w-28)*1.9/len(line))))
            gfx.label(im, (12, y, w-24, step), "-", "172d42", size, line)
    return im


def render():
    dest = gfx.GFX / "out/opening"
    dest.mkdir(parents=True, exist_ok=True)
    rows = (gfx.GFX / "opening.tsv").read_text(encoding="utf-8").splitlines()[1:]
    for i, row in enumerate(rows):
        start, stop, x, y, w, h, accent, heading, body = row.split("\t")
        assert float(start) < float(stop)
        x, y, w, h = map(int, (x, y, w, h))
        assert 0 <= x < x+w <= 640 and 0 <= y < y+h <= 448
        layer = Image.new("RGBA", (640, 448))
        art = poster(w, h, accent, heading) if body == "@poster" else plate(w, h, accent, heading, body)
        layer.alpha_composite(art, (x, y))
        layer.save(dest / f"op{i:02d}.png")
    # The moving staffroll_01 heading has a white fill and a black outline.
    # Composite over the Japanese line at x=220, y=436-43*t, clipping at the frame boundaries.
    im = Image.new("RGBA", (200, 34), "#172d42")
    gfx.label(im, (0, 0, 200, 34), "-", "ffffff", 24, "Staff Credits")
    im.save(dest / "staffroll_01.png")
    return len(rows) + 1


if __name__ == "__main__":
    print(render(), "movie layers")
