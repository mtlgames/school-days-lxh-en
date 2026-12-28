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
| `title.001` | logo: School Days L×H, small katakana スクールデイズ. The logo is English already: keep (D5). |
| `name.*`, `stymenu.035`-`.046` voice names | leftovers of another game on the engine (Saint Beast): check in-game they never show |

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
| `koujimv.sfd` | "under construction" doodle with handwriting (placeholder movie: check it is reachable) |

## BG stills
OCR sweep: see the section below.
