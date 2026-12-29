import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from Program.Config import Config


def test_tool_identity_fields():
    assert Config.name_tool == "SonicX"
    assert Config.type_tool == "Multi-Tools"
    assert Config.coding_tool == "Python 3"
    assert Config.creator == "expo"


def test_version_uses_major_minor_format():
    assert re.fullmatch(r"\d+\.\d+", Config.version_tool)


def test_website_placeholder_is_none_string():
    assert Config.website == "None"


def test_repository_urls_point_to_main_branch():
    assert Config.github_tool == "https://github.com/exploitbey/SonicX"
    assert Config.url_config.endswith("/exploitbey/SonicX/main/Program/Config/Config.py")
    assert Config.url_downloads.endswith("/exploitbey/SonicX/archive/main.zip")
    assert "/exploitbey/SonicX/blob/main/LICENSE" in Config.license


def test_social_fields_have_no_scheme_prefix():
    assert Config.telegram == "t.me/sonicxtool"
    assert Config.gunslol == "guns.lol/expodev"


def test_platform_and_license_metadata():
    assert "Windows" in Config.platform
    assert "Linux" in Config.platform
    assert "GPL-3.0" in Config.copyright
