# School Days L×H (PS2) — English Translation Patch v{VERSION}

Unofficial English fan translation of **School Days L×H** (PlayStation 2, `SLPM-67015`, Interchannel-Holon, 2008).
This archive contains only the `xdelta3` patch and this README; no game data or pre-patched ISOs are included.

## Translation status

| Part | Status |
|---|---|
| Dialogue, choices, backlog, episode titles | Translated (all 25,824 script and ELF strings; proportional font and word-wrapped backlog) |
| Menus, save/load, ending list, music player, system dialogs | Translated (saves work both ways between the Japanese disc and English builds) |
| Title screen, episode cards, in-game graphics | Translated (716 redrawn stills across `BG`/`SYS`/`SV`; official `School Days L×H` logo keeps its small `スクールデイズ` katakana) |
| Opening movie and ending credits | Translated (all 15 lettered Sofdec movies: opening profiles, `staffroll_01`, and all ending staff rolls) |
| Name entry | Not applicable (game has no name entry) |
| Voice acting, songs, animated scene FMV backgrounds | Original Japanese audio kept; text baked into animated cutscene FMVs stays untouched |
| PS2 BIOS memory card browser title | Left in Japanese for console compatibility |

## Base dump and patched image hashes

Verify your unmodified Japanese ISO before patching:

- **Base dump (`School Days LxH (Japan).iso`, `SLPM-67015`, dual-layer DVD-9):**
  - {BASE}
  - MD5: `cd2aed1b76280772f30117361eea9a40`
- **Patched ISO (`schooldays_en.iso`):**
  - {PATCHED}

## How to patch

Use **Delta Patcher** (GUI, Windows/macOS/Linux) or the `xdelta3` command-line tool:

```sh
xdelta3 -d -s "School Days LxH (Japan).iso" SchoolDaysLxH_EN_v{VERSION}.xdelta schooldays_en.iso
```

## Playing and save compatibility

- **Cold boot required:** Always start the patched ISO from a cold boot. Never load emulator savestates made on the
  Japanese disc or an older patch version, as savestates hold old executable code and graphics memory.
- **Memory card saves:** In-game memory card saves (`BISLPM-67015`) are fully compatible in both directions between
  the Japanese original and every English patch build.
- **Tested in:** PCSX2 (v2.8.2 and headless QA builds) with a Japanese PS2 BIOS and default settings (no cheats,
  PNACH patches, or texture packs). All patch changes live inside the rebuilt ISO for clean emulator and real-hardware
  (OPL) compatibility.

## Known issues

- Text baked into animated scene FMV clips (e.g., moving background signs or sliding notes) remains as in the original
  Japanese video; all static graphics (`BG`/`SYS`/`SV`) and the 15 lettered movies (opening profiles and all ending
  credits) are translated.
- The PS2 BIOS memory card browser icon title remains Japanese for console compatibility.
- Report any bugs, typos, overflow, or freezes at: https://github.com/mtlgames/school-days-lxh-en/issues

## Credits & licence

- Project repository & source: https://github.com/mtlgames/school-days-lxh-en
- Font: M PLUS Rounded 1c Medium (SIL Open Font License 1.1)
- Tools and English translation: MIT Licence.
- **School Days L×H** is © STACK · School Days Production Committee 2007 / © 2007–2008 Interchannel-Holon Inc.
  This is an unofficial fan translation with no affiliation with the rights holders. Do not distribute pre-patched ISOs.
- Made with extensive AI assistance (Claude by Anthropic, Codex by OpenAI, and Gemini by Google).
