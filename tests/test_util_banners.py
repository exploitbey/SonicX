import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from Program.Config import Util

ANSI_PATTERN = re.compile(r"\x1b\[[0-9;]*m")


def test_banner_color_leaves_spaces_untouched():
    assert Util.SonicBannerColor("A B") == (
        "\x1b[38;2;0;240;255mA\x1b[0m \x1b[38;2;0;215;255mB\x1b[0m"
    )


def test_banner_color_preserves_newlines_and_blank_lines():
    result = Util.SonicBannerColor("A\n\nB")
    assert result.count("\n") == 2
    assert "\n\n" in result


def test_banner_color_uses_palette_on_second_row():
    result = Util.SonicBannerColor("A\nA")
    colors = re.findall(r"38;2;(\d+);(\d+);(\d+)", result)
    assert colors == [("0", "240", "255"), ("0", "215", "255")]


def test_banner_color_does_not_color_braille_blank():
    result = Util.SonicBannerColor("⠀")
    assert result == "⠀"


def test_banner_color_empty_input():
    assert Util.SonicBannerColor("") == ""


def test_main_color_colors_only_border_characters():
    result = Util.MainColor("─x")
    assert result.startswith("\x1b[38;2;0;140;255m─\x1b[0m")
    assert result.endswith("x")
    assert "\x1b" not in result[-1]


def test_main_color_keeps_plain_letters_unwrapped():
    assert Util.MainColor("hello") == "hello"


def test_main_color_newlines_are_not_styled():
    result = Util.MainColor("─\n─")
    assert result.count("\x1b[0m") == 2
    assert "\x1b[0m\n\x1b[" in result


def test_main_color_two_starts_with_documented_gradient():
    result = Util.MainColor2("ab")
    assert result == (
        "\x1b[38;2;0;102;255ma\x1b[0m\x1b[38;2;12;111;255mb\x1b[0m"
    )


def test_main_color_two_colors_whitespace_too():
    result = Util.MainColor2(" ")
    assert result == "\x1b[38;2;0;102;255m \x1b[0m"


def test_main_color_two_preserves_line_breaks():
    result = Util.MainColor2("a\nb")
    assert result.count("\n") == 1
    assert ANSI_PATTERN.sub("", result) == "a\nb"


def test_precomputed_banners_contain_escape_sequences():
    for banner in (Util.tor_banner, Util.dox_banner, Util.osint_banner):
        assert "\x1b[38;2;" in banner
        assert ANSI_PATTERN.sub("", banner).strip()
        assert ANSI_PATTERN.sub("", banner).startswith("╔═[") or "SONIC-X" in ANSI_PATTERN.sub("", banner)
