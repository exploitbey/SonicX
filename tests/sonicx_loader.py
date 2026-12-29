import builtins
import importlib.util
import itertools
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROGRAM = ROOT / "Program"
if str(PROGRAM) not in sys.path:
    sys.path.insert(0, str(PROGRAM))

_names = itertools.count(1)
_ansi_pattern = re.compile(r"\x1b\[[0-9;]*m")


def strip_ansi(text):
    return _ansi_pattern.sub("", text)


def script_path(name):
    return PROGRAM / name


def load_script(name):
    module_name = f"sonicx_under_test_{next(_names)}"
    spec = importlib.util.spec_from_file_location(module_name, script_path(name))
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


class UtilRecorder:
    def __init__(self):
        self.slow = []
        self.titles = []
        self.continued = 0
        self.reset = 0
        self.errors = []
        self.choices = []
        self.numbers = []
        self.censored = []


def neutralize_util(monkeypatch, recorder=None):
    from Config import Util

    recorder = recorder or UtilRecorder()

    def slow(text):
        recorder.slow.append(text)

    def title(text):
        recorder.titles.append(text)

    def continue_():
        recorder.continued += 1

    def reset():
        recorder.reset += 1

    def error(exc):
        recorder.errors.append(exc)

    def error_choice():
        recorder.choices.append("choice")

    def error_number():
        recorder.numbers.append("number")

    def error_platform():
        recorder.numbers.append("platform")

    def error_module(exc):
        recorder.errors.append(exc)

    def censored(text):
        recorder.censored.append(text)

    monkeypatch.setattr(Util, "Slow", slow)
    monkeypatch.setattr(Util, "Title", title)
    monkeypatch.setattr(Util, "Continue", continue_)
    monkeypatch.setattr(Util, "Reset", reset)
    monkeypatch.setattr(Util, "Error", error)
    monkeypatch.setattr(Util, "ErrorChoice", error_choice)
    monkeypatch.setattr(Util, "ErrorNumber", error_number)
    monkeypatch.setattr(Util, "ErrorPlatform", error_platform)
    monkeypatch.setattr(Util, "ErrorModule", error_module)
    monkeypatch.setattr(Util, "Censored", censored)
    monkeypatch.setattr(Util.time, "sleep", lambda seconds: None)
    return recorder


def feed_input(monkeypatch, answers):
    queue = iter(answers)
    prompts = []

    def fake_input(prompt=""):
        prompts.append(prompt)
        try:
            return next(queue)
        except StopIteration:
            raise AssertionError(f"script requested more input; prompts={prompts!r}")

    monkeypatch.setattr(builtins, "input", fake_input)
    return prompts


class FakeResponse:
    def __init__(self, status_code=200, json_data=None, text="", content=b"", cookies=None):
        self.status_code = status_code
        self._json_data = json_data
        self.text = text
        self.content = content if content else text.encode("utf-8")
        self.cookies = cookies or {}
        self.headers = {}

    def json(self):
        if isinstance(self._json_data, Exception):
            raise self._json_data
        if self._json_data is None:
            raise ValueError("no json payload")
        return self._json_data
