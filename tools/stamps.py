"""The lettered movies in the build: every picture decodes without a bitstream error, no time on a packet where no
picture starts beyond the dump's, and the decode times never run backwards (the dump's never do).

  python -X utf8 tools/stamps.py [build/schooldays_en.iso]"""
import bisect
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import disc
import movie

ROOT = Path(__file__).resolve().parents[1]


def times(data):
    """(pictures, stamped packets where no picture starts, steps back in decode time)."""
    slots = movie.video_slots(data)
    offsets = [p for p, *_ in movie.pictures(b"".join(data[o:o + n] for o, n, _ in slots))]
    at, orphans, last, back = 0, 0, 0, 0
    for _, length, stamp in slots:
        if stamp:
            k = bisect.bisect_left(offsets, at)
            orphans += not (k < len(offsets) and offsets[k] < at + length)
            dts = movie.read_stamp(data[stamp[0] + stamp[1] - 5:])  # the PTS where there is no DTS
            back += dts < last
            last = dts
        at += length
    return len(offsets), orphans, back


def decode(path):
    """(frames the demuxer and decoder give, their complaints)"""
    run = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries",
                          "stream=nb_read_frames", "-of", "csv=p=0", str(path)], capture_output=True, text=True,
                         errors="replace", stdin=subprocess.DEVNULL, check=True)
    return int(run.stdout.split()[0].rstrip(",")), run.stderr.strip().splitlines()


def main(iso):
    bad = 0
    with disc.ISO.open("rb") as a, open(iso, "rb") as b, tempfile.TemporaryDirectory() as tmp, \
            ThreadPoolExecutor() as pool:
        old, new = disc.files(a), disc.files(b)
        jobs = []
        for arc, index, *_ in movie.movies():
            name, off, size = disc.afs(a, old[arc][0])[index]
            was = times(disc.read(a, old[arc][0], size, off))
            name, off, size = disc.afs(b, new[arc][0])[index]
            data = disc.read(b, new[arc][0], size, off)
            path = Path(tmp) / f"{arc}_{index}.sfd"
            path.write_bytes(data)
            jobs.append((f"{arc} {index} {name}", was, times(data), pool.submit(decode, path)))
        for label, was, now, job in jobs:
            frames, errors = job.result()
            if now[1] > was[1] or now[2] > was[2] or frames != was[0] or errors:
                bad += 1
                print(f"{label}: orphan times {was[1]} -> {now[1]}, steps back {was[2]} -> {now[2]}, "
                      f"frames {was[0]} -> {frames}, {len(errors)} decoder lines {errors[:2]}")
    print(f"stamps: {len(jobs)} movies, {bad} problems")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else ROOT / "build/schooldays_en.iso"))
