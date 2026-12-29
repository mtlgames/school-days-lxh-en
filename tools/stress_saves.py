"""Generate English stress saves and the all-chapter-titles card from work/saves/base.ps2.

  python -X utf8 tools/stress_saves.py

Creates:
  work/saves/stress_en_full.ps2    all 230 slots filled with widest English chapter title + widest BCD date + all endings
  work/saves/stress_en_locked.ps2  0 endings unlocked (for ??? unknown endings and 0% display)
  work/saves/all_titles.ps2        all unique English chapter titles packed into slots 0..N-1 (14 pages of LOAD)
"""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
sys.path.append(str(ROOT / "tools/debug"))
import font  # noqa: E402
import mc  # noqa: E402
import save  # noqa: E402
import script_text  # noqa: E402
import width_gate  # noqa: E402

BASE = ROOT / "work/saves/base.ps2"
OUT_DIR = ROOT / "work/saves"
WIDE_DATE = bytes([0, 0x58, 0x58, 0x23, 0, 0x28, 0x12, 0x28])  # BCD 28/12/28 23:58:58


def unique_titles():
    """Sorted list of unique English chapter titles (after font.latin), widest first."""
    docs = script_text.load()
    en_map, _ = script_text.english(docs)
    seen = {}
    for e, box in width_gate.grouped(docs):
        if box == "title" and e["id"] in en_map:
            t = en_map[e["id"]][0]
            seen.setdefault(t, width_gate.px(e["en"] or t))
    return [t for t, _ in sorted(seen.items(), key=lambda kv: (-kv[1], kv[0]))]


def build_all():
    if not BASE.exists():
        sys.exit(f"stress_saves: missing {BASE}; run tools/debug/regen.py first")
    titles = unique_titles()
    widest = titles[0]

    # 1. stress_en_full.ps2: widest English title in every slot, widest date, all 26 endings unlocked
    card = mc.Card(BASE)
    data = save.edit(card.read(save.FILE), title=widest, fill=True, endings=True)
    card.write(save.FILE, data)
    card.save(OUT_DIR / "stress_en_full.ps2")

    # 2. stress_en_locked.ps2: 0 endings unlocked (system endings bitmask = 0)
    card = mc.Card(BASE)
    raw = bytearray(card.read(save.FILE))
    struct.pack_into("<I", raw, save.ENDINGS, 0)
    card.write(save.FILE, bytes(raw))
    card.save(OUT_DIR / "stress_en_locked.ps2")

    # 3. all_titles.ps2 (slots 0..79, pages 1-10) and all_titles_2.ps2 (remaining titles, pages 1-4)
    # The LOAD/SAVE list displays 10 pages x 8 slots = 80 slots per card.
    for part, chunk in ((1, titles[:80]), (2, titles[80:])):
        card = mc.Card(BASE)
        raw = bytearray(card.read(save.FILE))
        base_slot = bytearray(raw[save.SLOTS:save.SLOTS + save.SLOT])
        base_slot[save.DATE:save.DATE + 8] = WIDE_DATE
        for i, title in enumerate(chunk):
            slot = bytearray(base_slot)
            enc = title.encode("cp932")
            assert len(enc) < save.TITLE_SIZE, (title, len(enc))
            slot[save.TITLE:save.TITLE + save.TITLE_SIZE] = enc.ljust(save.TITLE_SIZE, b"\0")
            raw[save.SLOTS + i * save.SLOT:save.SLOTS + (i + 1) * save.SLOT] = slot
        struct.pack_into("<I", raw, save.ENDINGS, 0x07FFFFFF)
        card.write(save.FILE, bytes(raw))
        card.save(OUT_DIR / ("all_titles.ps2" if part == 1 else "all_titles_2.ps2"))

    print(f"stress_saves: wrote stress_en_full.ps2 ({widest!r}), stress_en_locked.ps2, all_titles.ps2 (80), all_titles_2.ps2 ({len(titles) - 80})")
    return 0


if __name__ == "__main__":
    sys.exit(build_all())
