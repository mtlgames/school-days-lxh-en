# Japanese drawn as graphics (survey)

Sources: `.spc` containers in SYS.AFS (= SYS2.AFS, byte-identical: patch both) and BG/BG2.AFS, decoded by
`tools/tim2.py` / `tools/bgdump.py`; thumbnails with `tools/montage.py`. Movies are Sofdec (`.sfd`, MPEG-1 640x352
or 640x448). D5: translate all of it.

## SYS.AFS
| Picture | Japanese |
|---|---|
| `album.000` | heading アルバム/Album |
| `chart.000`, `.001` | flowchart heading フローチャート and button legend |
| `chart.002`-`.008` | labels オープニング, 第一章-第五章, エンディング |
| `cl.001` | completion screen labels (6 rows) |
| `help.000` | whole button-help screen |
| `logo.005` | fiction disclaimer |
| `shortcut.001` | episode menu (「崩壊」から ... 10 titles) |
| `sndmenu.000`, `.001` | volume/voice settings labels, character names, icon/name options |
| `stymenu.000`-`.046` | options menu: two page plates, headings, values, buttons |
| `title.000` | copyright line in the background: `© STACK・School Days 製作委員会 2007` |
| `title.001` | logo: School Days L×H, small katakana スクールデイズ. The logo is English already: keep (D5). |
| `name.*` | name entry of another game on the engine (Saint Beast) |

**Never shown** (phase 2, `debug.md` §Leftovers): `album`, `chart`, `cl`, `help`, `name`, `shortcut`, `sndmenu`,
`stymenu`. No redraw needed; left to do in SYS: `logo.005` and `title.000`.

`title.005` (START, LOAD, ...), `title.003`/`.004` and the `logo.000`-`.004` company logos are English already.

## SV.BIN (LZSS, then the same container: 24 pictures; in-game system UI)
| Picture | Japanese |
|---|---|
| `17`, `18` | name plates 西園寺 世界, 桂 言葉 |
| `22` | セーブしますか？ dialog (YES/NO already English) |

## Movies (MV/MV2.AFS)
| File | Japanese |
|---|---|
| `sdop.sfd` (MV and MV2, entry 0) | train ad at 00:26.50 (middle poster, 妹に乾杯!!), phone prompts, notes, character cards (name, voice actor, profile notes), theme song and staff credits |
| `MV_END`, `END_PT`, `MV_N_END.sfd` | staff roll (full credits) |
| `staffroll_01` | caption スタッフロール |
| `koujimv.sfd` | "under construction" doodle with handwriting (placeholder movie). Never shown: only `opening6.zpk` plays it, which nothing calls |

## BG stills (BG.AFS, BG2.AFS; OCR sweep `work/gfx/bg_ocr.tsv`, 538 hits, 173 with Japanese)
| Group | Examples | Japanese |
|---|---|---|
| Episode number cards | `*_Sub_title_0N`, `*_SUB_TITLE_0N` (6) | 第一話-第五話, 最終話 |
| Episode title cards | `*titleB_*`, `*TITLEB_*`, `EP_0N` (~60) | 第N話/エピローグ + 「title」 under the English logo (keep the logo). Flat white on black: render by script |
| Phone screens / mail | `3_02s_C08_005A`, `5_04se_B02_003`, `6_05kb_b01_002c.0` | mail bodies, call time, input UI |
| Notes, blackboards | `2_01_R03_003b`, `2_01_B01_005`, `6_05sd_E_001`, `kouji` | handwriting |
| Tickets, book, coupon | `3_02s_A00_003`, `3_02k_B_005`, `2_01k_A_005.0`, `5_04sa_i08_007_pan.0` | ticket/coupon/book text |
| Signs, posters | `4_03*` (festival banner 榊野学園祭, cafe posters), `2_01_M07_001`, `common_055a_b_001*`, `*_L_006_PAN` (timetable), `5_04sa_J00_001` | most numerous: one sign repeats across many stills, so patch per region |

OCR recall on small or handwritten text is low. The insert phase must also view every still in a scene that has a
hit (same scene prefix), not just the hit files.

## English redraws, phase 6

`python -X utf8 tools/phase6.py` renders all groups under ignored `gfx/out/` and checks the 741 texture sizes against
the original images. Use Pillow, NumPy and OpenCV. The generators use the repository font. Sources for the stills
are in `work/gfx/{bg,sys,sv}` from the survey. `bgdump.py` extracts BG. For SYS use `tim2.py` on the unpacked
containers, for SV use `tim2.parts` and `tim2.decode` after `disc.unlzss`. Preserve alpha and palette indices on
insertion, especially in multi-picture files. See `gfx.patch` and `gfx.repack`.

| Group | Generator | Coverage and verification |
|---|---|---|
| System | `gfx.render("system")`, `gfx.system_edits` | Both SYS copies and SV, 5 images. `python -X utf8 tools/gfx.py system --pilot` built the pilot. Cold boot title copyright checked at 2× in `work/systemshot.png`. |
| Cards | `gfx_cards.render()` | 6 episode numbers, 59 title cards and 6 epilogues. The main logo stays per D5. `1_TITLE` has only the logo. `gfx/cards.tsv` follows the actual images. `gfx_cards.menu()` maps the titles into save and ending lists. |
| Episodes 1–3 | `gfx_early.render()` | 210 stills including 60 extra variants. Blackboard menu `ひょっとこ` confirmed as `Hyottoko` (`3_02s_U_001`/`U02_001`); `Piyo Tako` confirmed. |
| Episode 4 | `gfx_festival.render()` | 255 stills, including 91 extra variants and kitchen sticky notes `4_03sb_G03_012.0`/`014.0`. `4_03sa_D_002A.3` is an eye. All cafe menus (`4_03sb_L_003`), sticky notes, election tally board (`4_03kas_C_003`), festival orders, and layered corridor signs verified in-game. |
| Episodes 5–6 and shared | `gfx_late.render()` | 202 stills, including 57 additional variants. Station sign `西原巳` corrected to `Nishi-Harami` (`6_05kc_05KC_H_003`); farewell chalkboard (`6_05sd_E_001`) refined. OCR false positives were `5_04ka_I00_013_PAN`, `5_04se_b04_001a.2`, `6_05ka_A05_005`, `6_05o_j05_008c.0`. |

Phase 8 graphics verification resolved every open check above:
- Station readings verified against the game's own Romanized timetables/maps: `Harasaka`, `Gakuenmae`, `Sutaku Center`, `Ane`, `Imouto`, `Kami-Haramasu`, `Haramasu`, `Shimo-Haramasu`, `Ninpu Park`, `Taikyo`, `Yokozakashita`, `Nishi-Harami`, `Haramihama`, `Higashi-Harami`.
- `4_03sb_G03_012.0` and `4_03sb_G03_014.0` kitchen notes added, `4_03sb_L_003` blurred lines replaced, `4_03kas_C_003` chalk tallies redrawn uniformly, and `ocr_jp.py` across all 743 rendered textures reports zero remaining readable Japanese outside the kept D5 `スクールデイズ` logo.

## Insertion (phase 7)
`build.py` adds `gfx_insert.edits()` and `movie.edits()`; `writes.py` checks nothing else changed.
- Stills: `gfx.patch` writes only changed texels, the original alpha kept. Episode number cards (`*Sub_title*`) use
  alpha as the lettering mask: the textures are transparent around black-outlined white letters, which the PNG
  export in `work/gfx` flattens to opaque, so `gfx_cards.NUMBER` is the box whose alpha comes from the redraw.
  BG/BG2 end up smaller. Cache: `work/cache/gfx`.
- Movies (Sofdec: MPEG program stream, MPEG-1 video): only the video packet payloads and their times are rewritten. A
  GOP with lettering, and the one after it, is encoded again closed, no bigger than before, zero-filled. The movies'
  own quantiser matrices are too fine to shrink a group with: new groups use the default matrices; the movie's
  sequence header follows the last re-encoded group only if the next one has none. Cache: `work/cache/movie`.
- Packet times: the originals give PTS by display index, and a reference picture's DTS is the PTS of the frame with
  its decode number. `movie.restamp` follows that. A packet where no picture starts loses its stamp (0xFF stuffing,
  same length), as does a PTS-only packet now starting with a picture whose DTS differs. `tools/stamps.py` checks.

### Movies

Use `python -X utf8 tools/movie_frames.py` for reference sheets. Keep existing audio and synchronize to the
original movie duration.

- `gfx_credits.render()` generates six black scrolling English strips with baseline-aligned paired columns (`anchor="ms"`). Match the two indices per row of
  `gfx/endings.tsv` by archive index. 821 is in MV, the others in MV2. The ending theme credits change, and
  the sixth version omits the insert song. Source is the actual staff roll, with readings cross-checked against
  [the PS2 cast and staff](https://www.mobygames.com/game/217465/school-days-lxh/credits/ps2/).
  Staff readings verified in phase 8: `Takahiro Mizushima` (corrected from `Daichu Mizushima`), `Noriyoshi Oba`, `Hitoshi Ebisu`, `Tamotsu Yokokawa`, `Yoshiko Mori`.
- `gfx_opening` draws the cards of both `sdop.sfd` copies (identical), Sekai's phone `Mail`/`Menu` softkeys, and the `staffroll_01` heading.
  `gfx/opening.tsv` (columns: header of `tools/gfx_opening.py`) places each card by decoded frame number, with
  position keys that follow the Japanese, opacity for dissolves, turned boxes for the phone prompts and a hole for
  the phone over the notebook. Coordinates were measured on every segment by template matching. A new or moved key
  needs a look at the composited frame. The cards condense small or partly obscured notes. For the opening staff
  see [the original credits](https://www.mobygames.com/game/33889/school-days/). The English logo, the phone's
  Yes/Yes!/Yes!!! and the niceboat joke stay.
- Verified in PCSX2 cold boot (phase 8): all 15 lettered movies (`sdop.sfd`, `staffroll_01`, and all ending rolls) play end-to-end with zero Sofdec errors (`tools/movie.py` `spread_zeros` + preserved `vbv_buffer_size`) and zero freezes.
