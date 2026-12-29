# Visual-QA reviewer brief - School Days L×H (PS2)

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original ROM's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, the sheet is too small: `issue`
  "unreadable at sheet scale", so it gets re-shot, rather than a guess at the text. Where text is small, zoom into it with
  `python -X utf8 tools/skill.py sheet.py SHEET.png --crop x,y,w,h --zoom 3 --out <scratch>/<your chunk>/crop.png` and read that. Keep every file you write in
  your chunk's own folder: parallel reviewers overwrote each other's helper scripts in a shared one.
- When something looks wrong, open the same id from `tour_jp/` (`sheet.py EN.png --compare JP.png`). If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- Zoom into every Yes/No prompt, selection box, menu row and speech bubble: a few pixels of misalignment don't show
  at sheet scale. To measure one: `python -X utf8 tools/skill.py inkbox.py SHOT.png x,y,w,h`.

## Judge
An `issue` is any of:
- Japanese still visible (outside the standing non-bugs below);
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- layout a player reported after release, every one passed by sheet reviewers: a cursor or icon covering a letter;
  two choices joined on one line or under one cursor; a page whose first row is blank; text left over from the
  previous entry or screen (a name plate or line end not erased); a credits or list line cut at a page edge;
  Japanese pixels left beside English;
- a list whose entries open a detail view (mail, quest, item or card description, log page) with no opened entry
  on the sheet: the tour never showed that box, so nobody has checked it (`issue`: "detail view not toured");
- a name that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok`:
- text still typing out, a box mid-fade or mid-scroll (including opening-movie character profile notebook cards caught mid-slide-in/out across screen edges, and scrolling ending credits entering/exiting the top/bottom edges), a cursor caught mid-blink;
- a map or scene still loading after a warp, or blank/fade frames during scene/movie transitions;
- anything identical in the original's sheet;
- the official `School Days L×H` logo (on title screen, episode title cards, and opening movie) keeps its small katakana `スクールデイズ` per project decision D5;
- the opening movie keeps the original phone `Yes` / `Yes!` / `Yes!!!` labels and `niceboat` joke;
- subtitle lines do not display speaker names on screen (speaker names appear only in the backlog in `[Name]` brackets, matching the original game);
- backlog lines dynamically word-wrap full paragraphs at word spaces (matching the original's fixed-byte wrap), so a one-word last line in the BACKLOG screen is normal word-wrap behavior, not a broken subtitle break; likewise, when the backlog exceeds 14 visible lines, the game's own bottom-up scroll clips the topmost entry at the top of the BACKLOG frame (identical to the original);
- text baked into the ~1,240 animated scene FMVs (background posters, train timetables, phone screens, or anime gag callouts like the pink `刹那` pop-in during the harem epilogue clip `6_99HR`) is untouched original cutscene video per D12; the 15 lettered movies (`sdop.sfd`, `staffroll_01`, and the ending credits) and all redrawn `BG`/`SYS`/`SV` stills are translated;
- decorative illegible chalk squiggles or distant low-resolution background scribbles that are equally illegible in the original Japanese art;
- original English UI graphics (`START`, `LOAD`, `REPLAY`, `ENDLIST`, `MUSIC`, `SAVE`, `YES`, `NO`, `SELECT`, `PAGE`) kept as-is from the Japanese release;
- subtle 480i interlace/scaling softness from PS2 GS output matching the original disc.

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
