"""The dump is the disc the notes describe (fast: the full SHA-1 is tools/check_rom.py's job)."""
from pathlib import Path

import pytest

ISO = Path(__file__).resolve().parents[1] / "rom/School Days LxH (Japan).iso"


@pytest.mark.skipif(not ISO.exists(), reason="no dump in rom/")
def test_dump_is_slpm_67015():
    assert ISO.stat().st_size == 6855360512
    with ISO.open("rb") as f:
        f.seek(306 * 2048)
        assert b"SLPM_670.15" in f.read(57)
        f.seek(307 * 2048)
        assert f.read(4) == b"\x7fELF"
