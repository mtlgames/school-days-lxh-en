# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D8 are the owner's standing answers, given in the harness prompt (D4 is the skill's default).

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-28 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first) |
| D2 | 2026-12-28 | Romanization source for names | official, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons |
| D3 | 2026-12-28 | Credits | stay Japanese, translate | English |
| D4 | 2026-12-28 | Abbreviations | engine work first (default), abbreviate | Skill default: engine work first |
| D5 | 2026-12-28 | Graphics text left in Japanese | none (default), list | Translate all (titles, menus, banners, cards); keep the original Japanese logo only if it has no official English version |
| D6 | 2026-12-28 | Specs and plans | need approval, pre-approved | Pre-approved, every checkpoint; commit and push to main at each phase end. Never `gh release create`, never change repo visibility: the run ends at a built, verified release zip (for v1.0 replaced by D14) |
| D7 | 2026-12-28 | Existing saves or savestates | - | None: build the debug tool |
| D8 | 2026-12-28 | Review agent | agent[:model[:effort]] | `codex`, run with the skill's `review_agent.py` / `vqa.py` |
| D9 | 2026-12-29 | Font (decided under D6, not asked) | the game's own one-byte letters, proportional letters | Proportional: M PLUS Rounded 1c Medium (OFL), close to the game's Japanese font. A 592 px subtitle line holds about 62 letters instead of 49 |
| D10 | 2026-12-29 | Old saves (decided under D6, not asked) | warn in the README, keep them working | Saves work both ways between the Japanese game and every English build (`docs/re/script.md` "Save map") |
| D11 | 2026-12-29 | Dialogue (under D6) | literal syntax, spoken English | Conversational US English. Retain honorifics, pauses, relationship changes and timed reveals. Preserve the extraction and correct six apparent speaker mix-ups only in English (see `docs/re/script.md`). |
| D12 | 2026-12-29 | Movie lettering (under D6) | replace Japanese in the moving image, time English panels to the image | Notebook panels for the opening profiles and a separate scrolling strip per ending theme. Check timing and coverage during insertion. |
| D13 | 2026-12-29 | Patch carry limit `MAX_CARRY_MB` (under D6, D5, D12) | 16 MB default, raise to fit translated movies and stills | Raise `MAX_CARRY_MB` to 260 MB (`tools/release.py`). `patchaudit.py` shows ~240 MB carried, all genuine translation content: ~193 MB across 15 re-encoded English-lettered Sofdec movies (D12), ~46 MB across 716 redrawn English TIM2 stills (D5), and ~1.6 MB of scripts, font, and ELF hooks; 0.0 MB of original data carried verbatim. |
| D14 | 2026-12-30 | Publish v1.0 (lifts D6 for this release) | hold, publish | The user said to publish, with a "Nice Boat" joke in the release. The joke is in the GitHub release notes; the patch and zip are unchanged (the game's own staff credits already have a niceboat gag). |
