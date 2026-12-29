import datetime as real_datetime
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from Program.Config import Util


class FrozenClock:
    @classmethod
    def now(cls):
        return real_datetime.datetime(2026, 3, 8, 14, 5, 9)


def freeze_clock(monkeypatch):
    monkeypatch.setattr(Util, "datetime", SimpleNamespace(datetime=FrozenClock))


def test_day_hour_string_uses_expected_layout(monkeypatch):
    freeze_clock(monkeypatch)
    assert Util.current_time_day_hour() == "2026-03-08 14:05:09"


def test_hour_string_pads_single_digits(monkeypatch):
    freeze_clock(monkeypatch)
    assert Util.current_time_hour() == "14:05:09"


def test_midnight_keeps_zero_padding(monkeypatch):
    class Midnight:
        @classmethod
        def now(cls):
            return real_datetime.datetime(2026, 1, 1, 0, 0, 0)

    monkeypatch.setattr(Util, "datetime", SimpleNamespace(datetime=Midnight))
    assert Util.current_time_hour() == "00:00:00"
    assert Util.current_time_day_hour() == "2026-01-01 00:00:00"


def test_time_strings_have_same_length(monkeypatch):
    freeze_clock(monkeypatch)
    assert len(Util.current_time_day_hour()) == 19
    assert len(Util.current_time_hour()) == 8
