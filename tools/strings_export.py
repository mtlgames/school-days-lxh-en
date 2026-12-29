"""Export build/strings.tsv (for textcover.py), build/text.tsv (for qa_gate.py --export),
and work/qa/cover/elf_map.lua (runtime address/text -> string IDs for tools/lua/textcov.lua).

  python -X utf8 tools/strings_export.py [build/schooldays_en.iso]
"""
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
sys.path.append(str(ROOT / "tools/debug"))
import disc  # noqa: E402
import elf  # noqa: E402
import font  # noqa: E402
import script_text  # noqa: E402
import viewer  # noqa: E402
import width_gate  # noqa: E402

OUT_STRINGS = ROOT / "build/strings.tsv"
OUT_TEXT = ROOT / "build/text.tsv"
OUT_LUA = ROOT / "work/qa/cover/elf_map.lua"


def elf_runtime_addrs(iso_path):
    """Return {orig_hex_id: runtime_addr_int} for every ELF string in the built ISO."""
    orig_elf = script_text.original_elf()
    with open(iso_path, "rb") as f:
        built_elf = disc.read(f, *disc.files(f)[script_text.ELF])
    refs = elf.references(orig_elf)
    out = {}
    for a, box, old, room in elf.strings(orig_elf):
        ident = f"{a:x}"
        # If moved to elf.FREE, every ptr reference now holds the relocated address
        ptrs = [r for kind, r in refs.get(a, []) if kind == "ptr"]
        if ptrs:
            new_a, = struct.unpack_from("<I", built_elf, ptrs[0] - elf.BASE)
            out[ident] = new_a
        else:
            out[ident] = a
    return out


def string_hex_id(ident, box):
    """Unique hex ID for textcover.py matching viewer.py / textcov.lua."""
    if box == "name":
        return 0x90000000 + int(ident.split("_")[1])
    m = re.fullmatch(r"s([12])_(\d+)_([0-9a-f]+)(?:\.\d+|_log)?", ident)
    if m:
        return viewer.text_id(int(m[1]), int(m[2]), int(m[3], 16))
    return int(ident, 16)


def lua_str(s):
    raw = s.encode("cp932")
    out = ['"']
    for b in raw:
        if b == 0x5C:
            out.append("\\\\")
        elif b == 0x22:
            out.append('\\"')
        elif 0x20 <= b <= 0x7E:
            out.append(chr(b))
        else:
            out.append(f"\\x{b:02x}")
    out.append('"')
    return "".join(out)


def main(argv):
    iso = Path(argv[0]) if argv else ROOT / "build/schooldays_en.iso"
    docs = script_text.load()
    en_map, _ = script_text.english(docs)
    str_rows, txt_rows = [], []
    titles_by_en = {}
    names_by_en = {}
    endings_by_en = {}
    for e, box in width_gate.grouped(docs):
        ident = e["id"]
        hx = string_hex_id(ident, box)
        str_rows.append(f"{ident}\t{hx:x}")
        en_raw = e["en"] or (en_map.get(ident, ("",))[0])
        jp_clean = e["jp"].replace("\t", " ").replace("\n", "\\n")
        en_clean = en_raw.replace("\t", " ").replace("\n", "\\n")
        txt_rows.append(f"{ident}\t{box}\t{jp_clean}\t{en_clean}")
        if box == "title" and ident in en_map:
            titles_by_en.setdefault(en_map[ident][0], []).append(hx)
        elif box == "name" and ident in en_map:
            names_by_en.setdefault(en_map[ident][0], []).append(hx)
        elif box == "ending" and ident in en_map:
            endings_by_en.setdefault(en_map[ident][0], []).append(hx)

    OUT_STRINGS.parent.mkdir(parents=True, exist_ok=True)
    OUT_STRINGS.write_text("\n".join(str_rows) + "\n", encoding="utf-8", newline="\n")
    OUT_TEXT.write_text("\n".join(txt_rows) + "\n", encoding="utf-8", newline="\n")

    # Build runtime ELF address -> orig hex ID map for textcov.lua
    addrs = elf_runtime_addrs(iso) if iso.exists() else {}
    OUT_LUA.parent.mkdir(parents=True, exist_ok=True)
    lines = ["return {", "  addrs = {"]
    for orig_id, rt_addr in sorted(addrs.items()):
        lines.append(f"    [0x{rt_addr:x}] = 0x{orig_id},")
    lines.append("  },")
    lines.append("  titles = {")
    for text, ids in sorted(titles_by_en.items()):
        lines.append(f"    [{lua_str(text)}] = {{{', '.join(f'0x{i:x}' for i in ids)}}},")
    lines.append("  },")
    lines.append("  names = {")
    for text, ids in sorted(names_by_en.items()):
        lines.append(f"    [{lua_str(text)}] = {{{', '.join(f'0x{i:x}' for i in ids)}}},")
    lines.append("  },")
    lines.append("  endings = {")
    for text, ids in sorted(endings_by_en.items()):
        lines.append(f"    [{lua_str(text)}] = {{{', '.join(f'0x{i:x}' for i in ids)}}},")
    lines.append("  },")
    lines.append("}")
    OUT_LUA.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"strings_export: {len(str_rows)} strings -> {OUT_STRINGS.name}, {len(titles_by_en)} unique titles, {len(names_by_en)} unique names")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
