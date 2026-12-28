# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| `disc.md` | two-volume disc, AFS, LZSS | mostly verified; guesses marked |
| `script.md` | script bytecode, text opcodes, relocation, `script/` and the way back | verified by full parse and roundtrip |
| `font.md` | GAKU_M.FNT glyph format and order, the game's text drawers, the proportional-text patch | verified in the emulator |
| `elf.md` | ELF layout, text ranges, free space, Ghidra scripts | verified unless marked |
| `debug.md` | debug tool, main modes, script VM state, text drawing, save data, leftovers | verified in the emulator unless marked |
| `graphics.md` | survey of Japanese drawn as graphics and in movies | SYS, SV.BIN, movies viewed; BG by OCR |
