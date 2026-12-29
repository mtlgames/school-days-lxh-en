"""Draw the episode numbers, episode cards and epilogues. Match them to the save menu."""
from PIL import Image
import gfx


NUMBER = (385, 20, 625, 78)  # the episode number on the cards whose alpha is the lettering


def titles():
    lines = (gfx.GFX / "cards.tsv").read_text(encoding="utf-8").splitlines()
    return [line.split("\t") for line in lines[1:]]


def menu():
    names = {"１話": "Episode 1"}
    for stem, key, title in titles():
        if stem.startswith(("6", "EP_")):
            names[key] = title
            names[f"最終話｢{key}｣"] = f"Final Episode: {title}"
        else:
            names[f"{stem[0]}話｢{key}｣"] = f"Episode {stem[0]}: {title}"
            names[f"{stem[0]}話｢{key}｣より"] = f"From Episode {stem[0]}: {title}"
    names["最終話｢一途な想いは報われて｣"] = names["最終話｢一途な思いは報われて｣"]
    return names


def render():
    images = {}
    for stem, _, title in titles():
        im = Image.open(gfx.ORIG / "bg" / (stem + ".png")).convert("RGBA")
        episode = {"6": "Final Episode", "E": "Epilogue"}.get(stem[0], "Episode " + stem[0])
        top = 198 if stem in ("1_titleB_1", "2_01s_titleB_02S") else 225
        paper, ink = ("ffffff", "666666") if im.getpixel((0, 0))[0] == 255 else ("000000", "ffffff")
        gfx.label(im, (35, top, 570, 44), paper, ink, 24, f"{episode}: {title}")
        images["bg/" + stem] = im
    for n in range(1, 7):
        stem = f"{n}_Sub_title_0{n}" if n < 5 else f"{n}_SUB_TITLE_0{n}"
        im = Image.open(gfx.ORIG / "bg" / (stem + ".png")).convert("RGBA")
        # The card's alpha is the lettering: clear the Japanese with its black outline, then draw white with one.
        im.paste((0, 0, 0, 0), NUMBER)
        gfx.label(im, (385, 20, 240, 58), "-", "ffffff", 34, "Final Episode" if n == 6 else f"Episode {n}", stroke=2)
        images["bg/" + stem] = im
    target = gfx.GFX / "out/cards"
    (target / "bg").mkdir(parents=True, exist_ok=True)
    for name, im in images.items():
        im.save(target / f"{name}.png")
    return images


if __name__ == "__main__":
    print(len(render()), "cards")
