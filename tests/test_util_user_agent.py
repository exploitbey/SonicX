import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from Program.Config import Util

DEFAULT_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/109.0.5414.120 Safari/537.36"
)


def write_agent_file(root, content):
    headers = root / "2-Input" / "Headers"
    headers.mkdir(parents=True, exist_ok=True)
    (headers / "UserAgent.txt").write_text(content, encoding="utf-8")


def test_user_agent_selected_from_file(tmp_path, monkeypatch):
    write_agent_file(tmp_path, "Agent-One/1.0\nAgent-Two/2.0\n")
    monkeypatch.setattr(Util, "tool_path", str(tmp_path))
    captured = {}

    def fake_choice(options):
        captured["options"] = list(options)
        return options[1]

    monkeypatch.setattr(Util.random, "choice", fake_choice)
    assert Util.ChoiceUserAgent() == "Agent-Two/2.0"
    assert captured["options"] == ["Agent-One/1.0", "Agent-Two/2.0"]


def test_user_agent_file_lines_are_stripped(tmp_path, monkeypatch):
    write_agent_file(tmp_path, "  MyAgent/3.0  \r\n")
    monkeypatch.setattr(Util, "tool_path", str(tmp_path))
    assert Util.ChoiceUserAgent() == "MyAgent/3.0"


def test_blank_lines_are_ignored(tmp_path, monkeypatch):
    write_agent_file(tmp_path, "\n   \nOnlyAgent/1.0\n\n")
    monkeypatch.setattr(Util, "tool_path", str(tmp_path))
    monkeypatch.setattr(Util.random, "choice", lambda options: options[0])
    assert Util.ChoiceUserAgent() == "OnlyAgent/1.0"


def test_missing_agent_file_returns_default(tmp_path, monkeypatch):
    monkeypatch.setattr(Util, "tool_path", str(tmp_path))
    assert Util.ChoiceUserAgent() == DEFAULT_UA


def test_empty_agent_file_returns_default(tmp_path, monkeypatch):
    write_agent_file(tmp_path, "")
    monkeypatch.setattr(Util, "tool_path", str(tmp_path))
    assert Util.ChoiceUserAgent() == DEFAULT_UA


def test_file_with_only_whitespace_returns_default(tmp_path, monkeypatch):
    write_agent_file(tmp_path, "\n\n\t\n")
    monkeypatch.setattr(Util, "tool_path", str(tmp_path))
    assert Util.ChoiceUserAgent() == DEFAULT_UA
