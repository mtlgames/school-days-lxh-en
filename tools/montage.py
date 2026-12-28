"""Labelled thumbnail pages of pictures of any size: python -X utf8 tools/montage.py OUT_PREFIX PNG|DIR ..."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

W, H, COLS, ROWS = 320, 224, 4, 6


def main(argv):
    out, files = argv[0], []
    for a in map(Path, argv[1:]):
        files += sorted(a.glob("*.png")) if a.is_dir() else [a]
    for page in range(0, len(files), COLS * ROWS):
        sheet = Image.new("RGB", (COLS * W, ROWS * (H + 14)), (90, 0, 90))
        draw = ImageDraw.Draw(sheet)
        for i, f in enumerate(files[page:page + COLS * ROWS]):
            x, y = i % COLS * W, i // COLS * (H + 14)
            im = Image.open(f).convert("RGBA")
            label = f"{f.stem} {im.width}x{im.height}"
            im.thumbnail((W - 4, H))
            bg = Image.new("RGBA", im.size, (70, 70, 90, 255))
            bg.alpha_composite(im)
            sheet.paste(bg.convert("RGB"), (x, y + 14))
            draw.text((x + 2, y + 1), label, fill=(255, 255, 0))
        path = f"{out}{page // (COLS * ROWS):02d}.png"
        sheet.save(path)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1:])
