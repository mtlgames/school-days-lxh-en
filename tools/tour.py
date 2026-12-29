"""Phase 8 QA tour: menus, stress saves, all chapter titles, all speakers, dialogue crops, in-game graphics/cards,
and lettered movies in PCSX2.

  python -X utf8 tools/tour.py [--iso ISO] [--out DIR] [--cover DIR] [--jobs N] [--resume] [--jp] [JOB ...]

Output PNG sheets land directly under --out (default work/qa/tour/) so qa_gate.py init tracks every sheet by ID.
With --jp, runs the identical tour on rom/School Days LxH (Japan).iso into work/qa/tour_jp/ for EN|JP pairing.
"""
import argparse
import hashlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
sys.path.append(str(ROOT / "tools/debug"))
import disc  # noqa: E402
import script_text  # noqa: E402
import width_gate  # noqa: E402
from skill import SKILL  # noqa: E402

sys.path.append(str(Path(SKILL) / "scripts"))
from pool import run_cmd, run_pool  # noqa: E402

ORIGINAL = str(disc.ISO)
BUILT = str(ROOT / "build/schooldays_en.iso")
WARP = str(ROOT / "tools/debug/warp.lua")
TEXTCOV = str(ROOT / "tools/lua/textcov.lua")
SFDCHK = str(ROOT / "tools/lua/sfd_check.lua")
FORCEMOV = str(ROOT / "tools/lua/force_movie.lua")
ELF_MAP = ROOT / "work/qa/cover/elf_map.lua"
SHEET_PY = str(Path(SKILL) / "scripts/sheet.py")
EMU_PY = str(Path(SKILL) / "scripts/emu.py")

def live_msgs():
    """All live (reachable) ELF msg IDs from script/elf.json (excludes unused chart-screen leftovers)."""
    docs = script_text.load()
    unused = {"23c698", "23c6b8", "23c6d0"}
    return [e["id"] for e in docs["elf.json"]["entries"] if e["box"] == "msg" and e["id"] not in unused]

# Dialogue crop box: bottom subtitle area of 640x480 PS2 frame, zoomed 2x for letter-by-letter readability
DLG_CROP = "0,320,640,150"


def is_blank(path):
    """True if frame is nearly uniform black/white (fade transition)."""
    a = np.asarray(Image.open(path).convert("RGB"))
    return float(a.std()) < 4.0


def dedupe_frames(paths, keep_blank=False):
    out, prev = [], None
    for p in paths:
        if not keep_blank and is_blank(p):
            continue
        h = hashlib.md5(p.read_bytes()).hexdigest()
        if h != prev:
            out.append(p)
            prev = h
    return out


def make_sheets(shots, out_dir, prefix, cols=2, per_sheet=4, div=1, crop=None, zoom=None):
    """Assemble shots into one or more sheets under out_dir: prefix.png (or prefix_01.png, ...)."""
    if not shots:
        return []
    written = []
    chunks = [shots[i:i + per_sheet] for i in range(0, len(shots), per_sheet)]
    for idx, chunk in enumerate(chunks, 1):
        name = f"{prefix}.png" if len(chunks) == 1 else f"{prefix}_{idx:02d}.png"
        dest = out_dir / name
        cmd = [sys.executable, "-X", "utf8", SHEET_PY, *map(str, chunk), "--cols", str(cols), "--out", str(dest)]
        if crop:
            cmd += ["--crop", crop]
        if zoom:
            cmd += ["--zoom", str(zoom)]
        else:
            cmd += ["--div", str(div)]
        subprocess.run(cmd, cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
        written.append(dest)
    return written


def run_emu(iso, run_dir, frames, scripts_list, vars_list, sav=None, shots=None, shot_every=None, timeout=900,
            use_textcov=True):
    """Run one headless PCSX2 job into run_dir."""
    run_dir.mkdir(parents=True, exist_ok=True)
    for old in list(run_dir.glob("f*.png")) + [run_dir / "memcard1.ps2", run_dir / "final.png"]:
        old.unlink(missing_ok=True)
    cmd = [sys.executable, "-X", "utf8", EMU_PY, iso, "--out", str(run_dir), "--frames", str(frames),
           "--timeout", str(timeout)]
    if sav:
        cmd += ["--sav", str(sav)]
    for sc in scripts_list:
        cmd += ["--script", sc]
    if use_textcov and ELF_MAP.exists():
        cmd += ["--script", TEXTCOV, "--var", f"ELF_MAP='{ELF_MAP.as_posix()}'"]
    for v in vars_list:
        cmd += ["--var", v]
    if shots:
        cmd += ["--shots", ",".join(map(str, shots))]
    if shot_every:
        cmd += ["--shot-every", str(shot_every)]
    rc = run_cmd(cmd, run_dir / "emu.log", timeout + 120)
    return rc


def check_log_errors(run_dir, check_sfd=False, check_jp=False):
    log_p = run_dir / "log.txt"
    if not log_p.exists():
        return "missing log.txt"
    text = log_p.read_text(encoding="utf-8", errors="replace")
    if check_sfd and "SFD_ERROR" in text:
        hit = next(line for line in text.splitlines() if "SFD_ERROR" in line)
        return f"Sofdec error: {hit}"
    if check_jp and "JP_DRAWN" in text:
        hits = [line for line in text.splitlines() if "JP_DRAWN" in line]
        return f"Japanese drawn at runtime: {hits[:3]}"
    return None


def sample_speakers():
    """Return 66 viewer IDs covering every speaker in script/names.json (prefers log entries, else sub)."""
    docs = script_text.load()
    want = {e["jp"]: e["id"] for e in docs["names.json"]["entries"]}
    found = {}
    for d in docs.values():
        for e in d["entries"]:
            sp = e.get("speaker")
            if sp in want and e["box"] == "log" and sp not in found:
                found[sp] = e["id"].removesuffix("_log")
    for d in docs.values():
        for e in d["entries"]:
            sp = e.get("speaker")
            if sp in want and e["box"] == "sub" and sp not in found:
                found[sp] = e["id"]
    return [found[jp] for jp in want if jp in found]


# ---------------------------------------------------------------------------------------------------------------------
# Job definitions: each returns 0 on success, non-zero on failure.

def job_menu_boot(ctx):
    """Cold boot logos including logo.005 fiction disclaimer."""
    d = ctx.cover / "menu_boot"
    rc = run_emu(ctx.iso, d, 1300, [], [], shots=[360, 480, 620, 820, 1020, 1180], use_textcov=not ctx.jp)
    if rc:
        return rc
    shots = dedupe_frames(sorted(d.glob("f*.png")))
    make_sheets(shots, ctx.out, "menu_boot", cols=2, per_sheet=4, div=1)
    return 0 if shots else 1


def job_menu_group(ctx, name, subjobs):
    """Run several short menu warps and combine their final frames into one or more 2x2 full-frame sheets."""
    picked = []
    for sub, scene, frames, extra_vars, sav in subjobs:
        d = ctx.cover / f"{name}__{sub}"
        rc = run_emu(ctx.iso, d, frames, [WARP], [f"SCENE='{scene}'", *extra_vars], sav=sav,
                     shots=[frames - 10], use_textcov=not ctx.jp)
        if rc:
            print(f"{name}/{sub}: emu failed rc={rc}")
            return rc
        err = check_log_errors(d, check_jp=not ctx.jp)
        if err:
            print(f"{name}/{sub}: {err}")
            return 1
        fs = sorted(d.glob("f*.png"))
        if not fs:
            return 1
        # Copy individual shot with clean name for inkbox checks too
        shot_copy = d / f"{sub}.png"
        shutil.copy(fs[-1], shot_copy)
        picked.append(shot_copy)
    make_sheets(picked, ctx.out, name, cols=2, per_sheet=4, div=1)
    return 0


def job_stress_load(ctx):
    """Stress save: 230 slots filled with widest English chapter title + widest date; open LOAD, flip page, load."""
    d = ctx.cover / "menu_stress_load"
    sav = ROOT / ("work/saves/stress_full.ps2" if ctx.jp else "work/saves/stress_en_full.ps2")
    # Enter LOAD menu, shoot page 1, press right -> shoot page 2, press circle + left + circle -> load slot 1
    after = "150 start 100 down circle 380 right 120 circle 160 left 40 circle 600"
    rc = run_emu(ctx.iso, d, 2500, [WARP], ["SCENE='mode_1'", f"AFTER='{after}'"], sav=sav,
                 shots=[1050, 1220, 2400], use_textcov=not ctx.jp)
    if rc:
        return rc
    err = check_log_errors(d, check_jp=not ctx.jp)
    if err:
        print(f"menu_stress_load: {err}")
        return 1
    shots = sorted(d.glob("f*.png"))
    make_sheets(shots, ctx.out, "menu_stress_load", cols=2, per_sheet=4, div=1)
    return 0 if shots else 1


def job_all_titles(ctx):
    """Page through all_titles.ps2 (10 pages = 80 titles) and all_titles_2.ps2 (4 pages = 25 titles) in LOAD."""
    cards = [("p1", ROOT / ("work/saves/stress_full.ps2" if ctx.jp else "work/saves/all_titles.ps2"), 10),
             ("p2", ROOT / ("work/saves/stress_full.ps2" if ctx.jp else "work/saves/all_titles_2.ps2"), 4)]
    all_shots = []
    for tag, sav, pages in cards:
        d = ctx.cover / f"menu_all_titles_{tag}"
        after = f"150 start 100 down circle 420 right*{pages}/100 160"
        shot_frames = [1080 + 106 * i for i in range(pages)]
        rc = run_emu(ctx.iso, d, shot_frames[-1] + 250, [WARP], ["SCENE='mode_1'", f"AFTER='{after}'"], sav=sav,
                     shots=shot_frames, use_textcov=not ctx.jp)
        if rc:
            return rc
        err = check_log_errors(d, check_jp=not ctx.jp)
        if err:
            print(f"menu_all_titles/{tag}: {err}")
            return 1
        all_shots.extend(sorted(d.glob("f*.png")))
    sample = [all_shots[0], all_shots[4], all_shots[9], all_shots[-1]] if len(all_shots) >= 14 else all_shots[:4]
    make_sheets(sample, ctx.out, "menu_all_titles", cols=2, per_sheet=4, div=1)
    return 0 if all_shots else 1


def job_save_prompt(ctx):
    """Unobstructed save prompt between chapters (SV.BIN pictures 17, 18, 22)."""
    d = ctx.cover / "menu_save_prompt"
    rc = run_emu(ctx.iso, d, 950, [WARP], ["SCENE='s1_904'", "AFTER='350'"], shots=[750, 900],
                 use_textcov=not ctx.jp)
    if rc:
        return rc
    shots = dedupe_frames(sorted(d.glob("f*.png")))
    make_sheets(shots, ctx.out, "menu_save_prompt", cols=2, per_sheet=2, div=1)
    return 0 if shots else 1


def job_viewer_sheet(ctx, name, ids, per_sheet=4, crop=None, zoom=None):
    """Run tools/debug/viewer.py on specific IDs and tile into sheets."""
    d = ctx.cover / name
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, "-X", "utf8", str(ROOT / "tools/debug/viewer.py"), "--iso", ctx.iso, "--out", str(d),
           "--jobs", "1", "--per", "600", *ids]
    rc = run_cmd(cmd, d / "viewer.log", 1200)
    if rc:
        return rc
    shots = sorted(d.glob("b*/t*.png"))
    if not shots:
        return 1
    make_sheets(shots, ctx.out, name, cols=2, per_sheet=per_sheet, div=1, crop=crop, zoom=zoom)
    return 0


def job_speakers(ctx):
    """Show all 66 speakers in the backlog via viewer.py + textcov.lua."""
    d = ctx.cover / "menu_speakers_all"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True, exist_ok=True)
    # Build a single viewer lua table where EVERY speaker is displayed as kind='log' so backlog draws [Name]
    docs = script_text.load()
    want = {e["jp"]: e["id"] for e in docs["names.json"]["entries"]}
    picks = {}
    for layer in (1, 2):
        for p in sorted((ROOT / f"script/{layer}").glob("*.json")):
            doc = docs[f"{layer}/{p.name}"]
            for e in doc["entries"]:
                sp = e.get("speaker")
                if sp in want and sp not in picks and e["box"] in ("sub", "log"):
                    m = re.fullmatch(r"s([12])_(\d+)_([0-9a-f]+)(?:_log)?", e["id"])
                    if m:
                        picks[sp] = (int(m[1]), int(m[2]), int(m[3], 16))
    # Split into layer 1 and layer 2 runs using viewer.py directly (with kind='log' forced? No: viewer.py already
    # adds every 'sub' to backlog too if we press triangle, or we can just pass the log IDs & sub IDs!)
    # Better: use viewer.py's built() offset mapper and write a tiny view.lua with kind='log' for every speaker!
    import viewer
    by_layer = {1: [], 2: []}
    for sp, (la, num, off) in picks.items():
        by_layer[la].append((num, off))
    all_shots = []
    for la in (1, 2):
        if not by_layer[la]:
            continue
        sub = d / f"L{la}"
        sub.mkdir(parents=True, exist_ok=True)
        todo = {}
        for num, off in by_layer[la]:
            todo.setdefault((la, num), []).append(off)
        old_scripts = {(l, n): x for l, n, _, x in viewer.scripts.scripts() if (l, n) in todo}
        new_scripts = old_scripts if ctx.jp else viewer.built(ctx.iso, todo)
        rows = []
        for (l, num), offs in sorted(todo.items()):
            o_es = viewer.entries(old_scripts[l, num])
            n_es = viewer.entries(new_scripts[l, num])
            omap = {oe[1]: (ne[1], oe[2]) for oe, ne in zip(o_es, n_es, strict=True)}
            parts = [f"num={num}"]
            for off in offs:
                new_off, at = omap[off]
                tid = viewer.text_id(l, num, off)
                parts.append(f"{{kind='log',id={tid},off={new_off},at={at}}}")
            rows.append("{" + ",".join(parts) + "}")
        vpath = sub / "view.lua"
        vpath.write_text(f"return {{layer='{la}',\n" + ",\n".join(rows) + "}\n", encoding="utf-8")
        rc = run_emu(ctx.iso, sub, 80000, [WARP], ["SCENE='view'", f"VIEW='{vpath.as_posix()}'"],
                     timeout=900, use_textcov=not ctx.jp)
        if rc:
            return rc
        err = check_log_errors(sub, check_jp=not ctx.jp)
        if err:
            print(f"menu_speakers_all/L{la}: {err}")
            return 1
        all_shots.extend(sorted(sub.glob("t*.png")))
    # Sheet a sample of 8 speaker backlog frames (including widest speaker name_58)
    sample = all_shots[::max(1, len(all_shots) // 8)][:8]
    make_sheets(sample, ctx.out, "menu_speakers", cols=2, per_sheet=4, div=1)
    return 0 if all_shots else 1


def job_dialogue(ctx, name, scene, frames=2000, every=90):
    """Run a dialogue scene and produce zoomed 2x text-box crop sheets."""
    d = ctx.cover / name
    rc = run_emu(ctx.iso, d, frames, [WARP], [f"SCENE='{scene}'"], shot_every=every,
                 timeout=900, use_textcov=not ctx.jp)
    if rc:
        return rc
    err = check_log_errors(d, check_jp=not ctx.jp)
    if err:
        print(f"{name}: {err}")
        return 1
    shots = dedupe_frames(sorted(d.glob("f*.png")))
    # Filter to shots that actually have text pixels in the bottom subtitle band (skip pure fades/intros)
    text_shots = []
    for p in shots:
        band = np.asarray(Image.open(p).convert("L"))[340:440, 40:600]
        if int((band > 220).sum()) > 120:
            text_shots.append(p)
    picked = (text_shots or shots)[:8]
    make_sheets(picked, ctx.out, name, cols=2, per_sheet=4, crop=DLG_CROP, zoom=2)
    return 0 if picked else 1


def job_gfx_group(ctx, name, items, exact=False):
    """Cold-boot in-game shots of episode cards or redrawn BG stills."""
    picked = []
    for sub, scene, wait_frames in items:
        d = ctx.cover / f"{name}__{sub}"
        # Shoot exact peak frame (for timed overlays like episode numbers) or 3 frames after warp
        shot_at = [wait_frames] if exact else [wait_frames - 120, wait_frames - 60, wait_frames]
        rc = run_emu(ctx.iso, d, wait_frames + 30, [WARP], [f"SCENE='{scene}'"], shots=shot_at,
                     timeout=900, use_textcov=not ctx.jp)
        if rc:
            print(f"{name}/{sub}: emu failed rc={rc}")
            return rc
        fs = sorted(d.glob("f*.png"))
        best = fs[-1] if exact else (
            max(fs, key=lambda p: float(np.asarray(Image.open(p).convert("RGB")).std())) if fs else None
        )
        if not best:
            return 1
        dst = d / f"{sub}.png"
        shutil.copy(best, dst)
        picked.append(dst)
    make_sheets(picked, ctx.out, name, cols=2, per_sheet=4, div=1)
    return 0


def job_movie(ctx, name, scene, frames, every, force_movie=None, keep_tiles=8):
    """Play a lettered movie cold-boot in PCSX2, check for SFD_ERROR & freezes, build readable sheets."""
    d = ctx.cover / name
    scripts_list = [WARP, SFDCHK]
    vars_list = [f"SCENE='{scene}'"]
    if force_movie is not None:
        scripts_list.append(FORCEMOV)
        vars_list.append(f"FORCE_MOVIE={force_movie}")
    rc = run_emu(ctx.iso, d, frames, scripts_list, vars_list, shot_every=every, timeout=1200,
                 use_textcov=False)
    if rc:
        return rc
    err = check_log_errors(d, check_sfd=True)
    if err:
        print(f"{name}: {err}")
        return 1
    shots = sorted(d.glob("f*.png"))
    # Freeze detector: no run of 6+ consecutive identical non-blank shots!
    nonblank = [p for p in shots if not is_blank(p)]
    run_len, prev_h = 0, None
    for p in nonblank:
        h = hashlib.md5(p.read_bytes()).hexdigest()
        if h == prev_h:
            run_len += 1
            if run_len >= 5:
                print(f"{name}: FREEZE detected at {p.name} ({run_len + 1} identical non-blank shots)")
                return 1
        else:
            run_len, prev_h = 0, h
    uniq = dedupe_frames(shots)
    if len(uniq) < 3:
        print(f"{name}: too few distinct movie frames ({len(uniq)})")
        return 1
    # Sample evenly across the whole movie so start, middle, and end are all reviewed
    if len(uniq) > keep_tiles:
        idxs = [round(i * (len(uniq) - 1) / (keep_tiles - 1)) for i in range(keep_tiles)]
        uniq = [uniq[i] for i in idxs]
    make_sheets(uniq, ctx.out, name, cols=2, per_sheet=4, div=1)
    return 0


def build_jobs():
    """Return ordered {job_name: (group, fn)}."""
    jobs = {}

    # 1. Menus & System UI
    jobs["menu_boot"] = ("menus", job_menu_boot)
    jobs["menu_title"] = ("menus", lambda c: job_menu_group(c, "menu_title", [
        ("title", "title", 750, [], None),
        ("title_menu", "title_menu", 950, [], None),
        ("load_empty", "load_empty", 1150, [], None),
        ("replay_empty", "replay_empty", 1150, [], None),
    ]))
    jobs["menu_stress_load"] = ("menus", job_stress_load)
    jobs["menu_all_titles"] = ("menus", job_all_titles)
    jobs["menu_endlist"] = ("menus", lambda c: job_menu_group(c, "menu_endlist", [
        ("endlist", "endlist", 800, [], None),
        ("endlist_end", "endlist_end", 1450, [], None),
        ("endlist_locked", "endlist", 800, ["LOCKED=1"], ROOT / "work/saves/stress_en_locked.ps2"),
    ]))
    jobs["menu_music"] = ("menus", lambda c: job_menu_group(c, "menu_music", [
        ("music", "music", 800, [], None),
        ("music_end", "music_end", 1450, [], None),
        ("music_play", "music_play", 1100, [], None),
    ]))
    jobs["menu_pause_save"] = ("menus", lambda c: job_menu_group(c, "menu_pause_save", [
        ("pause", "pause", 1550, [], None),
        ("pause_load", "pause_load", 1800, [], None),
        ("pause_title", "pause_title", 1700, [], None),
        ("save_format", "save_format", 1750, [], None),
        ("save_quit", "save_quit", 2000, [], None),
        ("save_used", "save_used", 3150, [], None),
        ("replay_save", "replay_save", 950, [], None),
        ("backlog", "backlog", 1750, [], None),
    ]))
    jobs["menu_save_prompt"] = ("menus", job_save_prompt)
    jobs["menu_choices"] = ("menus", lambda c: job_menu_group(c, "menu_choices", [
        ("choice", "choice", 580, [], None),
        ("choice_cursor", "choice_cursor", 680, [], None),
        ("choice1", "s1_18_7a2", 620, [], None),
        ("choice2_widest", "s1_355_12d", 620, [], None),
    ]))
    jobs["menu_dialogs"] = ("menus", lambda c: job_viewer_sheet(c, "menu_dialogs", live_msgs(), per_sheet=4))
    jobs["menu_speakers"] = ("menus", job_speakers)

    # 2. Dialogue routes across all 6 episodes (zoomed 2x text-box crops)
    for name, scene in [
        ("dlg_ep1_open", "s1_1"),
        ("dlg_ep1_choice", "s1_5"),
        ("dlg_ep2_date", "s1_143"),
        ("dlg_ep3_kotonoha", "s1_198"),
        ("dlg_ep3_sekai", "s1_281"),
        ("dlg_ep4_festival", "s1_535"),
        ("dlg_ep4_pages", "s1_552"),
        ("dlg_ep5_start", "s2_1"),
        ("dlg_ep5_paris", "s2_108"),
        ("dlg_ep6_widest", "s2_521"),
        ("dlg_ep6_ending", "s2_386"),
        ("dlg_epilogue", "s2_836"),
    ]:
        if name == "dlg_ep1_choice":
            jobs[name] = ("dialogue", lambda c, n=name, s=scene: job_dialogue(c, n, s, frames=2400, every=120))
        else:
            jobs[name] = ("dialogue", lambda c, n=name, s=scene: job_dialogue(c, n, s))
    jobs["dlg_torture"] = ("dialogue", lambda c: job_viewer_sheet(
        c, "dlg_torture",
        ["s2_521_519", "s2_805_309", "s1_887_2dd", "s1_355_12d", "s1_552_8a", "s2_1_128", "s1_5_10", "s1_1_170"],
        per_sheet=4))

    # 3. In-game Graphics & Episode Cards (cold-boot shots)
    jobs["gfx_ep_numbers"] = ("graphics", lambda c: job_gfx_group(c, "gfx_ep_numbers", [
        ("ep1_num", "s1_1_a5", 530),
        ("ep2_num", "s1_25", 560),
        ("ep3_num", "s1_197", 530),
        ("ep4_num", "s1_394", 480),
        ("ep5_num", "s2_1", 630),
        ("ep6_num", "s2_401", 660),
    ], exact=True))
    jobs["gfx_ep_titles"] = ("graphics", lambda c: job_gfx_group(c, "gfx_ep_titles", [
        ("ep1_title", "s1_24_1c5e", 620),
        ("ep2_title", "s1_196_166a", 620),
        ("ep3_title", "s1_289_ab3", 620),
        ("ep4_title", "s1_644_4c0", 620),
        ("ep5_title", "s2_56_ed", 680),
        ("ep6_title", "s2_495_91e", 680),
        ("epilogue_title", "s2_387_205c", 680),
    ]))
    jobs["gfx_stills_early"] = ("graphics", lambda c: job_gfx_group(c, "gfx_stills_early", [
        ("hyottoko_board", "s1_381_23", 480),
        ("haramasu_sign", "s1_96_273", 520),
        ("train_map", "s1_24_12d8", 540),
    ]))
    jobs["gfx_stills_festival"] = ("graphics", lambda c: job_gfx_group(c, "gfx_stills_festival", [
        ("cafe_menu", "s1_870_3f2", 520),
        ("kitchen_notes", "s1_841_fd8", 520),
        ("election_board", "s1_553_b95", 520),
    ]))
    jobs["gfx_stills_late"] = ("graphics", lambda c: job_gfx_group(c, "gfx_stills_late", [
        ("farewell_board", "s2_826_3bf", 500),
        ("nishi_harami", "s2_519_1ce1", 540),
        ("pure_burger", "s2_95_1a0f", 540),
        ("phone_mail", "s2_452_130", 540),
    ]))

    # 4. Lettered Movies in PCSX2
    jobs["mov_sdop"] = ("movies", lambda c: job_movie(c, "mov_sdop", "s1_907", 8400, 120, keep_tiles=16))
    jobs["mov_mv_n_end"] = ("movies", lambda c: job_movie(c, "mov_mv_n_end", "s1_24_1cd6", 8400, 240, keep_tiles=8))
    jobs["mov_end_362"] = ("movies", lambda c: job_movie(c, "mov_end_362", "s2_652_ad1", 8000, 240, keep_tiles=8))
    jobs["mov_end_363"] = ("movies", lambda c: job_movie(c, "mov_end_363", "s2_519_2d85", 8000, 240, keep_tiles=8))
    jobs["mov_end_364"] = ("movies", lambda c: job_movie(c, "mov_end_364", "s2_443_cf1", 8000, 240, keep_tiles=8))
    jobs["mov_end_365"] = ("movies", lambda c: job_movie(c, "mov_end_365", "s2_495_996", 8000, 240, keep_tiles=8))
    jobs["mov_end_366"] = ("movies", lambda c: job_movie(c, "mov_end_366", "s2_391_fa9", 8000, 240, keep_tiles=8))
    jobs["mov_mv_n_e_372"] = ("movies", lambda c: job_movie(c, "mov_mv_n_e_372", "s2_56_178", 8400, 240, keep_tiles=8))
    jobs["mov_staffroll_01"] = ("movies", lambda c: job_movie(c, "mov_staffroll_01", "s1_24_1cd6", 2400, 90,
                                                              force_movie=836, keep_tiles=8))
    return jobs


class Ctx:
    def __init__(self, iso, out, cover, jp):
        self.iso = iso
        self.out = out
        self.cover = cover
        self.jp = jp


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("jobs", nargs="*", help="job names or group names (menus, dialogue, graphics, movies)")
    ap.add_argument("--iso", default=BUILT)
    ap.add_argument("--jp", action="store_true", help="run JP reference tour into work/qa/tour_jp")
    ap.add_argument("--out", default=None)
    ap.add_argument("--cover", default=None)
    ap.add_argument("--jobs", dest="workers", type=int, default=4)
    ap.add_argument("--resume", action="store_true", help="skip jobs whose sheets are newer than ISO")
    a = ap.parse_args()

    iso = ORIGINAL if a.jp else a.iso
    out = Path(a.out or ("work/qa/tour_jp" if a.jp else "work/qa/tour")).resolve()
    cover = Path(a.cover or ("work/qa/cover_jp" if a.jp else "work/qa/cover/tour")).resolve()
    out.mkdir(parents=True, exist_ok=True)
    cover.mkdir(parents=True, exist_ok=True)

    # Ensure build/strings.tsv & elf_map.lua exist for EN runs
    if not a.jp:
        subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/strings_export.py"), iso], cwd=ROOT, check=True)
        shutil.copy(ROOT / "build/strings.tsv", cover / "strings.tsv")

    all_jobs = build_jobs()
    if not a.jobs:
        todo = list(all_jobs)
    else:
        todo = []
        for tok in a.jobs:
            if tok in all_jobs:
                todo.append(tok)
            else:
                grp = [k for k, (g, _) in all_jobs.items() if g == tok]
                if not grp:
                    sys.exit(f"tour: unknown job or group {tok!r}; choices: {list(all_jobs)}")
                todo.extend(grp)
        todo = list(dict.fromkeys(todo))

    iso_mtime = Path(iso).stat().st_mtime
    if a.resume:
        kept = []
        for name in todo:
            existing = list(out.glob(f"{name}.png")) + list(out.glob(f"{name}_[0-9][0-9].png"))
            if existing and all(p.stat().st_mtime >= iso_mtime for p in existing):
                print(f"skip (up to date): {name}", flush=True)
            else:
                kept.append(name)
        todo = kept

    ctx = Ctx(iso, out, cover, a.jp)

    def run_one(name):
        # Clear stale sheets for this job before re-running
        for old in list(out.glob(f"{name}.png")) + list(out.glob(f"{name}_[0-9][0-9].png")):
            old.unlink(missing_ok=True)
        return all_jobs[name][1](ctx)

    res = run_pool(todo, run_one, workers=a.workers)
    bad = [n for n, r in res.items() if r != "ok"]
    print(f"tour ({'JP' if a.jp else 'EN'}): {len(res)} jobs -> {out}; failed: {bad or 'none'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
