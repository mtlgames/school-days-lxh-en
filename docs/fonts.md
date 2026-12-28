# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `assets/fonts/MPLUSRounded1c-Medium.ttf` | https://github.com/google/fonts/tree/main/ofl/roundedmplus1c, 1.060 | OFL 1.1 (`assets/fonts/OFL.txt`) | yes, as rendered glyphs | one-byte text (`tools/font.py`), texture lettering and movie credits (`tools/gfx*.py`) | font drawn at 22 px, 0.9 wide, four levels. Label sizes and colors follow the original artwork |
