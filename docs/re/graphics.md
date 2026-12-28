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
| `sdop.sfd` (opening, also `sdop2`) | character cards (name, voice actor, profile notes), theme song and staff credits |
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
