import socket
import time

import pytest

from sonicx_loader import feed_input, load_script, neutralize_util, strip_ansi


class StopLoop(Exception):
    pass


class FakeSocket:
    def __init__(self, fail_connect=False, fail_send=False):
        self.fail_connect = fail_connect
        self.fail_send = fail_send
        self.timeout = None
        self.connected = None
        self.sent = None
        self.closed = False

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.closed = True

    def settimeout(self, value):
        self.timeout = value

    def connect(self, address):
        if self.fail_connect:
            raise OSError("connection refused")
        self.connected = address

    def sendall(self, data):
        if self.fail_send:
            raise OSError("send failed")
        self.sent = data


class FakeExecutor:
    def __init__(self, stop_on_submit=True, fail_on_enter=False):
        self.stop_on_submit = stop_on_submit
        self.fail_on_enter = fail_on_enter
        self.submitted = []

    def __enter__(self):
        if self.fail_on_enter:
            raise RuntimeError("pool unavailable")
        return self

    def __exit__(self, *args):
        return False

    def submit(self, fn, *args):
        self.submitted.append((fn, args))
        if self.stop_on_submit:
            raise StopLoop("stop pinger loop")
        return None


@pytest.fixture
def pinger(monkeypatch):
    recorder = neutralize_util(monkeypatch)
    module = load_script("Ip-Pinger.py")
    return module, recorder


def test_ping_ip_sends_payload_after_connect(pinger, monkeypatch, capsys):
    module, _ = pinger
    fake = FakeSocket()
    monkeypatch.setattr(socket, "socket", lambda *args, **kwargs: fake)
    ticks = iter([10.0, 10.25])
    monkeypatch.setattr(time, "time", lambda: next(ticks))

    module.PingIp("1.2.3.4", 443, 8)

    assert fake.timeout == 2
    assert fake.connected == ("1.2.3.4", 443)
    assert fake.sent == b"\x00" * 8
    assert fake.closed is True
    output = strip_ansi(capsys.readouterr().out)
    assert "Hostname: 1.2.3.4" in output
    assert "250.00ms" in output
    assert "port: 443" in output
    assert "bytes: 8" in output
    assert "status: succeed" in output


def test_ping_ip_reports_failure_on_connect_error(pinger, monkeypatch, capsys):
    module, _ = pinger
    fake = FakeSocket(fail_connect=True)
    monkeypatch.setattr(socket, "socket", lambda *args, **kwargs: fake)

    module.PingIp("10.0.0.9", 8080, 16)

    output = strip_ansi(capsys.readouterr().out)
    assert "status: fail" in output
    assert "time: 0ms" in output
    assert "port: 8080" in output
    assert fake.closed is True
    assert fake.sent is None


def test_ping_ip_reports_failure_on_send_error(pinger, monkeypatch, capsys):
    module, _ = pinger
    fake = FakeSocket(fail_send=True)
    monkeypatch.setattr(socket, "socket", lambda *args, **kwargs: fake)

    module.PingIp("10.0.0.9", 80, 4)

    output = strip_ansi(capsys.readouterr().out)
    assert "status: fail" in output
    assert fake.closed is True


def test_main_uses_default_port_and_bytes(pinger, monkeypatch):
    module, recorder = pinger
    feed_input(monkeypatch, ["example.org", "", ""])
    executor = FakeExecutor()
    monkeypatch.setattr(module.concurrent.futures, "ThreadPoolExecutor", lambda *args, **kwargs: executor)

    with pytest.raises(StopLoop):
        module.Main()

    assert executor.submitted == [(module.PingIp, ("example.org", 80, 64))]
    assert recorder.titles == ["Ip Pinger"]
    assert len(recorder.slow) == 1


def test_main_reads_custom_port_and_bytes(pinger, monkeypatch):
    module, _ = pinger
    feed_input(monkeypatch, ["10.0.0.1", "9000", "128"])
    executor = FakeExecutor()
    monkeypatch.setattr(module.concurrent.futures, "ThreadPoolExecutor", lambda *args, **kwargs: executor)

    with pytest.raises(StopLoop):
        module.Main()

    assert executor.submitted == [(module.PingIp, ("10.0.0.1", 9000, 128))]


def test_main_reports_pool_failure(pinger, monkeypatch):
    module, _ = pinger
    feed_input(monkeypatch, ["10.0.0.1", "", ""])
    executor = FakeExecutor(fail_on_enter=True)
    monkeypatch.setattr(module.concurrent.futures, "ThreadPoolExecutor", lambda *args, **kwargs: executor)

    with pytest.raises(RuntimeError):
        module.Main()
