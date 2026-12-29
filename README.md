# School Days L×H English translation

Unofficial English fan translation of **School Days L×H** (PlayStation 2, SLPM-67015, Interchannel-Holon, 2008): the
source text, artwork generators, and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a
memory card save or PCSX2 savestate helps most.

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

Known issues: none known; see [Issues](../../issues) for player reports. Always cold-boot the patched ISO rather than
loading savestates created on the Japanese disc or an earlier patch version (in-game memory card saves carry over both
ways).

Tested in **PCSX2** (v2.8.2 and headless QA builds with a Japanese PS2 BIOS, standard settings, no cheats or texture
packs).

## Supported base dump

- **Game:** School Days L×H (Japan) — PlayStation 2 dual-layer DVD-9 (`SLPM-67015`)
- **File:** `School Days LxH (Japan).iso`
- **Size:** 6,855,360,512 bytes
- **CRC32:** `3C3E274A`
- **MD5:** `cd2aed1b76280772f30117361eea9a40`
- **SHA-1:** `48d9a07ffd6c0ea22aee243bd33b04515b651b33`

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `gfx/` | Artwork tables and movie timing data for redrawn stills and lettered movies. |
| `src/` | R5900 EE assembly patch (`text.asm`: proportional font, centred text, backlog wrapping, portable saves). |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, graphics, movies, lint, QA, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ISO is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ISO

Needs Python 3.12+, `ffmpeg`/`ffprobe`, and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/school-days-lxh-en
cd school-days-lxh-en
# copy your dump to: rom/School Days LxH (Japan).iso
#   (6,855,360,512 bytes, SHA-1 48d9a07ffd6c0ea22aee243bd33b04515b651b33; checked by rom.sha1)
python -X utf8 tools/build.py                          # -> build/schooldays_en.iso
python -X utf8 tools/check.py                          # tests + text lint + width gate
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. Font: M PLUS Rounded 1c Medium (SIL Open Font License 1.1, `assets/fonts/OFL.txt`).
The original Japanese text in `script/` is STACK / School Days Production Committee / Interchannel-Holon Inc.'s and is
included only so the translation can be checked against it. **School Days L×H** is © STACK · School Days Production
Committee 2007 / © 2007–2008 Interchannel-Holon Inc.; this project is an unofficial fan translation and is not
affiliated with them. Do not share pre-patched ISOs.

This translation was made with extensive AI assistance (Claude by Anthropic, Codex by OpenAI, and Gemini by Google).
Corrections are very welcome.
