import json
from types import SimpleNamespace

import pytest

from sonicx_loader import feed_input, load_script, neutralize_util


class StopLoop(Exception):
    pass


class FakePool:
    instances = []

    def __init__(self, max_workers=None):
        self.max_workers = max_workers
        self.mapped = []
        FakePool.instances.append(self)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def map(self, fn, items):
        items = list(items)
        self.mapped.append(items)
        return [fn(item) for item in items]


@pytest.fixture
def generator(monkeypatch):
    FakePool.instances = []
    recorder = neutralize_util(monkeypatch)
    module = load_script("Ip-Generator.py")
    return module, recorder


def test_module_import_does_not_start_scanning(generator, monkeypatch):
    module, _ = generator
    monkeypatch.setattr(module, "Request", lambda: (_ for _ in ()).throw(AssertionError("scan started")))
    assert module.webhook == ""
    assert module.threads_number == 1
    assert module.number_valid == 0
    assert module.number_invalid == 0
    assert callable(module.SendWebhook)
    assert callable(module.IpCheck)
    assert callable(module.Request)
    assert callable(module.Main)


def test_send_webhook_posts_embed(generator, monkeypatch):
    module, _ = generator
    module.webhook_url = "https://discord.example/api/webhooks/1/token"
    module.username_webhook = "SonicX"
    module.avatar_webhook = "https://cdn.example/avatar.png"
    posted = []

    def fake_post(url, data=None, headers=None):
        posted.append((url, json.loads(data), headers))

    monkeypatch.setattr(module.requests, "post", fake_post)
    module.SendWebhook({"title": "Ip Valid !", "description": "```1.2.3.4```"})

    assert len(posted) == 1
    url, payload, headers = posted[0]
    assert url == module.webhook_url
    assert headers == {"Content-Type": "application/json"}
    assert payload["username"] == "SonicX"
    assert payload["avatar_url"] == "https://cdn.example/avatar.png"
    assert payload["embeds"][0]["title"] == "Ip Valid !"


def test_send_webhook_prints_request_error(generator, monkeypatch, capsys):
    module, _ = generator
    module.webhook_url = "https://discord.example/hook"
    module.username_webhook = "SonicX"
    module.avatar_webhook = "avatar"

    def broken_post(*args, **kwargs):
        raise module.requests.RequestException("gateway down")

    monkeypatch.setattr(module.requests, "post", broken_post)
    module.SendWebhook({"title": "x"})

    assert "Error sending webhook: gateway down" in capsys.readouterr().out


def test_ip_check_counts_valid_address(generator, monkeypatch, capsys):
    module, recorder = generator
    module.webhook = "n"
    module.number_valid = 0
    module.number_invalid = 0
    commands = []
    monkeypatch.setattr(module.random, "randint", lambda low, high: 7)

    def fake_run(command, **kwargs):
        commands.append((command, kwargs))
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(module.subprocess, "run", fake_run)
    module.IpCheck()

    assert module.number_valid == 1
    assert module.number_invalid == 0
    assert commands[0][0][-1] == "7.7.7.7"
    assert commands[0][1]["timeout"] == 0.1
    assert "Valid" in capsys.readouterr().out
    assert recorder.titles[-1] == "Ip Generator - Invalid: 0 - Valid: 1"


def test_ip_check_counts_invalid_address(generator, monkeypatch, capsys):
    module, recorder = generator
    module.webhook = "n"
    module.number_valid = 0
    module.number_invalid = 0
    monkeypatch.setattr(module.random, "randint", lambda low, high: 9)
    monkeypatch.setattr(module.subprocess, "run", lambda *args, **kwargs: SimpleNamespace(returncode=1))
    module.IpCheck()

    assert module.number_valid == 0
    assert module.number_invalid == 1
    assert "Invalid" in capsys.readouterr().out
    assert recorder.titles[-1] == "Ip Generator - Invalid: 1 - Valid: 0"


def test_ip_check_treats_subprocess_error_as_invalid(generator, monkeypatch, capsys):
    module, _ = generator
    module.webhook = "n"
    module.number_valid = 0
    module.number_invalid = 0

    def broken_run(*args, **kwargs):
        raise OSError("ping missing")

    monkeypatch.setattr(module.subprocess, "run", broken_run)
    module.IpCheck()

    assert module.number_invalid == 1
    assert module.number_valid == 0
    assert "Invalid" in capsys.readouterr().out


def test_ip_check_sends_webhook_for_valid_address(generator, monkeypatch):
    module, _ = generator
    module.webhook = "y"
    module.webhook_url = "https://discord.example/hook"
    module.username_webhook = "SonicX"
    module.avatar_webhook = "avatar"
    module.color_webhook = 0
    module.number_valid = 0
    module.number_invalid = 0
    posted = []
    monkeypatch.setattr(module.random, "randint", lambda low, high: 4)
    monkeypatch.setattr(module.subprocess, "run", lambda *args, **kwargs: SimpleNamespace(returncode=0))
    monkeypatch.setattr(module.requests, "post", lambda url, data=None, headers=None: posted.append((url, json.loads(data))))

    module.IpCheck()

    assert len(posted) == 1
    assert posted[0][0] == module.webhook_url
    embed = posted[0][1]["embeds"][0]
    assert embed["title"] == "Ip Valid !"
    assert "4.4.4.4" in embed["description"]


def test_request_maps_threads(generator, monkeypatch):
    module, _ = generator
    module.threads_number = 3
    calls = []
    monkeypatch.setattr(module, "IpCheck", lambda: calls.append("checked"))
    monkeypatch.setattr(module.concurrent.futures, "ThreadPoolExecutor", FakePool)

    module.Request()

    assert calls == ["checked"] * 3
    assert len(FakePool.instances) == 1
    assert FakePool.instances[0].max_workers == 3
    assert FakePool.instances[0].mapped == [[0, 1, 2]]


def test_request_reports_invalid_thread_configuration(generator, monkeypatch):
    module, recorder = generator
    module.threads_number = 0

    class BrokenPool(FakePool):
        def map(self, fn, items):
            raise ValueError("max_workers must be greater than 0")

    monkeypatch.setattr(module.concurrent.futures, "ThreadPoolExecutor", BrokenPool)
    module.Request()

    assert recorder.numbers == ["number"]


def test_main_stops_when_thread_count_is_not_numeric(generator, monkeypatch):
    module, recorder = generator
    feed_input(monkeypatch, ["n", "abc"])
    monkeypatch.setattr(module, "Request", lambda: (_ for _ in ()).throw(AssertionError("loop should not start")))

    module.Main()

    assert recorder.numbers == ["number"]
    assert module.webhook == "n"


def test_main_reads_webhook_and_threads_then_loops(generator, monkeypatch):
    module, _ = generator
    feed_input(monkeypatch, ["y", "https://discord.example/hook", "2"])
    checked_urls = []

    def fake_check(url):
        checked_urls.append(url)

    def stop_loop():
        raise StopLoop("done")

    module.CheckWebhook = fake_check
    monkeypatch.setattr(module, "Request", stop_loop)

    with pytest.raises(StopLoop):
        module.Main()

    assert checked_urls == ["https://discord.example/hook"]
    assert module.webhook == "y"
    assert module.webhook_url == "https://discord.example/hook"
    assert module.threads_number == 2
    assert module.number_valid == 0
    assert module.number_invalid == 0
