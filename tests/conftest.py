import builtins
import datetime
import os
import random
import sys
import time
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PROGRAM_DIR = ROOT / "Program"


class StopMain(Exception):
    pass


def _stop(*args, **kwargs):
    raise StopMain()


class _Color:
    BLACK = ""
    RED = ""
    GREEN = ""
    YELLOW = ""
    BLUE = ""
    MAGENTA = ""
    CYAN = ""
    WHITE = ""
    RESET = ""


def _build_config():
    mod = types.ModuleType("Config.Config")
    values = {
        "name_tool": "SonicX",
        "type_tool": "Multi-Tools",
        "version_tool": "1.0",
        "coding_tool": "Python 3",
        "language_tool": "EN",
        "creator": "expo",
        "platform": "Windows 10/11 & Linux",
        "website": "None",
        "github_tool": "https://github.com/exploitbey/SonicX",
        "telegram": "t.me/sonicxtool",
        "gunslol": "guns.lol/expodev",
        "url_config": "https://raw.githubusercontent.com/exploitbey/SonicX/main/Program/Config/Config.py",
        "url_downloads": "https://github.com/exploitbey/SonicX/archive/main.zip",
        "license": "https://github.com/exploitbey/SonicX/blob/main/LICENSE",
        "copyright": "Copyright (c) SonicX 'GPL-3.0 license'",
    }
    for key, value in values.items():
        setattr(mod, key, value)
    return mod, values


def _build_util(config_values):
    mod = types.ModuleType("Config.Util")
    for key, value in config_values.items():
        setattr(mod, key, value)
    mod.os = os
    mod.sys = sys
    mod.time = time
    mod.datetime = datetime
    mod.random = random
    mod.color = _Color()
    for name in ("BEFORE", "AFTER", "BEFORE_GREEN", "AFTER_GREEN", "INPUT", "INFO",
                 "ERROR", "ADD", "WAIT", "NOTE", "GEN_VALID", "GEN_INVALID", "INFO_ADD",
                 "blue", "white", "green", "reset", "red", "yellow", "cyan", "magenta"):
        setattr(mod, name, "")
    for banner in ("tor_banner", "dox_banner", "osint_banner", "wifi_banner", "phishing_banner",
                   "decrypted_banner", "encrypted_banner", "scan_banner", "sql_banner", "map_banner"):
        setattr(mod, banner, banner)
    mod.tool_path = str(ROOT)
    mod.current_time_day_hour = lambda: "2026-01-01 00:00:00"
    mod.current_time_hour = lambda: "00:00:00"
    mod.ChoiceUserAgent = lambda: "SonicX-Test-Agent/1.0"
    mod.SonicBannerColor = lambda text: text
    mod.MainColor = lambda text: text
    mod.MainColor2 = lambda text: text
    mod.Censored = lambda *args, **kwargs: None
    mod.Title = lambda *args, **kwargs: None
    mod.Clear = lambda *args, **kwargs: None
    mod.Slow = lambda *args, **kwargs: None
    mod.Continue = lambda *args, **kwargs: None
    mod.Reset = lambda *args, **kwargs: None
    mod.StartProgram = lambda *args, **kwargs: None
    mod.Error = lambda *args, **kwargs: None
    mod.ErrorChoiceStart = lambda *args, **kwargs: None
    mod.ErrorChoice = lambda *args, **kwargs: None
    mod.ErrorId = lambda *args, **kwargs: None
    mod.ErrorUrl = lambda *args, **kwargs: None
    mod.ErrorResponse = lambda *args, **kwargs: None
    mod.ErrorNumber = lambda *args, **kwargs: None
    mod.ErrorUsername = lambda *args, **kwargs: None
    mod.ErrorPlatform = lambda *args, **kwargs: None
    mod.ErrorModule = lambda *args, **kwargs: None
    mod.OnlyWindows = lambda *args, **kwargs: None
    mod.OnlyLinux = lambda *args, **kwargs: None
    return mod


class FakeResponse:
    def __init__(self, status_code=200, text="", content=None, headers=None, cookies=None):
        self.status_code = status_code
        self.text = text
        self.content = text.encode("utf-8") if content is None else content
        self.headers = headers or {}
        self.cookies = cookies or []


class FakeCookie:
    def __init__(self, name, secure=False, httponly=False):
        self.name = name
        self.secure = secure
        self._httponly = httponly

    def has_nonstandard_attr(self, key):
        return key.lower() == "httponly" and self._httponly


def _build_requests(session_get):
    mod = types.ModuleType("requests")

    class RequestException(Exception):
        pass

    mod.RequestException = RequestException
    exceptions = types.ModuleType("requests.exceptions")
    exceptions.RequestException = RequestException
    mod.exceptions = exceptions
    mod.get = _stop
    mod.post = _stop

    class Session:
        def get(self, url, *args, **kwargs):
            if session_get is None:
                raise StopMain()
            return session_get(url, *args, **kwargs)

        def post(self, url, *args, **kwargs):
            if session_get is None:
                raise StopMain()
            return session_get(url, *args, **kwargs)

    mod.Session = Session
    return mod, exceptions


def _build_socket():
    mod = types.ModuleType("socket")
    mod.AF_INET = 2
    mod.SOCK_STREAM = 1

    class gaierror(Exception):
        pass

    class timeout(Exception):
        pass

    mod.gaierror = gaierror
    mod.timeout = timeout
    mod.socket = _stop
    mod.gethostbyname = _stop
    mod.gethostbyaddr = _stop
    mod.create_connection = _stop
    return mod


def _build_ssl():
    mod = types.ModuleType("ssl")

    class SSLContext:
        def wrap_socket(self, *args, **kwargs):
            raise StopMain()

    mod.SSLContext = SSLContext
    mod.create_default_context = lambda *args, **kwargs: SSLContext()
    return mod


def _build_urllib3():
    mod = types.ModuleType("urllib3")
    exceptions = types.ModuleType("urllib3.exceptions")

    class InsecureRequestWarning(Warning):
        pass

    exceptions.InsecureRequestWarning = InsecureRequestWarning
    mod.exceptions = exceptions
    mod.disable_warnings = lambda *args, **kwargs: None
    return mod, exceptions


def _build_tkinter():
    mod = types.ModuleType("tkinter")

    class Tk:
        def __init__(self):
            raise StopMain()

    mod.Tk = Tk
    filedialog = types.ModuleType("tkinter.filedialog")
    filedialog.askopenfilename = _stop
    filedialog.askdirectory = _stop
    mod.filedialog = filedialog
    return mod, filedialog


def _build_webbrowser():
    mod = types.ModuleType("webbrowser")
    mod.opened = []
    mod.open_new_tab = lambda url: mod.opened.append(url) or True
    return mod


def load_program(filename, inputs=None, session_get=None):
    source_path = PROGRAM_DIR / filename
    source = source_path.read_text(encoding="utf-8")
    pending_inputs = list(inputs or [])

    def fake_input(prompt=""):
        if pending_inputs:
            return pending_inputs.pop(0)
        raise StopMain()

    config_mod, config_values = _build_config()
    util_mod = _build_util(config_values)
    package = types.ModuleType("Config")
    package.Util = util_mod
    package.Config = config_mod
    requests_mod, requests_exceptions = _build_requests(session_get)
    socket_mod = _build_socket()
    ssl_mod = _build_ssl()
    urllib3_mod, urllib3_exceptions = _build_urllib3()
    tk_mod, filedialog_mod = _build_tkinter()
    webbrowser_mod = _build_webbrowser()
    injected = {
        "Config": package,
        "Config.Util": util_mod,
        "Config.Config": config_mod,
        "requests": requests_mod,
        "requests.exceptions": requests_exceptions,
        "socket": socket_mod,
        "ssl": ssl_mod,
        "urllib3": urllib3_mod,
        "urllib3.exceptions": urllib3_exceptions,
        "tkinter": tk_mod,
        "tkinter.filedialog": filedialog_mod,
        "webbrowser": webbrowser_mod,
    }

    missing = object()
    saved_modules = {}
    original_input = builtins.input
    namespace = {
        "__name__": "sonicx_test_module",
        "__file__": str(source_path),
        "__builtins__": builtins,
    }

    for name, module in injected.items():
        saved_modules[name] = sys.modules.get(name, missing)
        sys.modules[name] = module

    builtins.input = fake_input
    try:
        exec(compile(source, str(source_path), "exec"), namespace)
    except StopMain:
        pass
    finally:
        builtins.input = original_input
        for name, previous in saved_modules.items():
            if previous is missing:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = previous

    return namespace


@pytest.fixture
def loader():
    return load_program
