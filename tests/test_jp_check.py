"""The leftover-Japanese gate must not go blind after English moves a script's strings."""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import jp_check  # noqa: E402


def test_japanese_after_a_longer_english_line_is_reported(tmp_path):
    left = "おはよう言葉さん".encode("shift_jis") + b"\0"
    assert "おはよう言葉さん" in jp_check.scan(tmp_path, "script", b"Hello world!\0" + left)
    assert jp_check.scan(tmp_path, "clean", b"Hello world!\0Morning, Kotonoha.\0") == ""
