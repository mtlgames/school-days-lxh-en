"""The disc writers. The whole image is compared by `tools/build.py --identity`; this is the part fast enough for a commit."""
import io
import random
import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import build  # noqa: E402
import disc  # noqa: E402
import lzss  # noqa: E402


def test_lzss_roundtrip():
    rnd = random.Random(1)
    for n in (0, 1, 17, 18, 19, 5000):
        data = bytes(rnd.choice(b"\0\0ab") for _ in range(n))
        assert disc.unlzss(lzss.pack(data)) == data


@pytest.mark.skipif(not disc.ISO.exists(), reason="no dump in rom/")
def test_archives_and_scripts_are_written_back_identical():
    with disc.ISO.open("rb") as f:
        for path, (lba, size) in disc.files(f).items():
            if not path.endswith(".AFS"):
                continue
            new, chunks = disc.pack_afs(f, lba, {})
            assert new == size, path
            if size < 10_000_000:
                assert b"".join(chunks) == disc.read(f, lba, size), path
            else:
                head = next(chunks)
                assert head == disc.read(f, lba, len(head)), path
            if path.startswith("SN"):
                for _, off, n in disc.afs(f, lba)[1::120]:
                    raw = disc.read(f, lba, n, off)
                    assert lzss.pack(disc.unlzss(raw)) == raw


@pytest.mark.skipif(not disc.ISO.exists(), reason="no dump in rom/")
def test_grown_entry():
    with disc.ISO.open("rb") as f:
        lba, _ = disc.files(f)["SN.AFS"]
        size, chunks = disc.pack_afs(f, lba, {1: b"x" * 5000})
        g = io.BytesIO(b"".join(chunks))
        assert len(g.getvalue()) == size
        old, new = disc.afs(f, lba), disc.afs(g, 0)
        assert [e[0] for e in new] == [e[0] for e in old]
        assert disc.read(g, 0, new[1][2], new[1][1]) == b"x" * 5000
        assert disc.read(g, 0, new[-1][2], new[-1][1]) == disc.read(f, lba, old[-1][2], old[-1][1])


def test_plan_moves_only_what_grew():
    fs = {"A": (300, 4096), "B": (302, 2048), "C": (303, 100), "Z": (disc.LAYER1 + 300, 2048)}
    assert build.plan(fs, {"B": 2000}) == {**fs, "B": (302, 2000)}
    assert build.plan(fs, {"A": 4097}) == {**fs, "A": (304, 4097)}
    assert build.plan(fs, {"A": 4097, "C": 2049}) == {**fs, "A": (305, 4097), "C": (303, 2049)}
    with pytest.raises(SystemExit):
        build.plan(fs, {"A": disc.LAYER1 * 2048})
