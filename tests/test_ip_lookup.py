import requests

from sonicx_loader import FakeResponse, feed_input, load_script, neutralize_util, strip_ansi

GEO_PAYLOAD = {
    "status": "success",
    "country": "United States",
    "countryCode": "US",
    "regionName": "California",
    "region": "CA",
    "zip": "94043",
    "city": "Mountain View",
    "lat": 37.4,
    "lon": -122.1,
    "timezone": "America/Los_Angeles",
    "isp": "Google LLC",
    "org": "Google",
    "as": "AS15169 Google LLC",
}


def test_lookup_requests_ip_api_and_renders_fields(monkeypatch):
    recorder = neutralize_util(monkeypatch)
    feed_input(monkeypatch, ["8.8.8.8"])
    calls = []

    def fake_get(url, *args, **kwargs):
        calls.append(url)
        return FakeResponse(json_data=GEO_PAYLOAD)

    monkeypatch.setattr(requests, "get", fake_get)
    load_script("Ip-Lookup.py")

    assert calls == ["http://ip-api.com/json/8.8.8.8"]
    rendered = "\n".join(recorder.slow)
    for expected in (
        "Valid",
        "United States (US)",
        "California (CA)",
        "94043",
        "Mountain View",
        "37.4",
        "-122.1",
        "America/Los_Angeles",
        "Google LLC",
        "AS15169 Google LLC",
    ):
        assert expected in rendered
    assert recorder.errors == []
    assert recorder.reset == 1
    assert recorder.continued == 1


def test_failed_lookup_falls_back_to_none_values(monkeypatch):
    recorder = neutralize_util(monkeypatch)
    feed_input(monkeypatch, ["10.0.0.1"])
    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: FakeResponse(json_data={"status": "fail"}))
    load_script("Ip-Lookup.py")

    rendered = "\n".join(recorder.slow)
    assert "Invalid" in rendered
    assert "None (None)" in rendered
    assert "Status    :" in rendered
    assert recorder.reset == 1


def test_network_error_goes_through_error_handler(monkeypatch):
    recorder = neutralize_util(monkeypatch)
    feed_input(monkeypatch, ["192.168.1.1"])

    def broken_get(*args, **kwargs):
        raise requests.ConnectionError("offline")

    monkeypatch.setattr(requests, "get", broken_get)
    module = load_script("Ip-Lookup.py")

    assert module is not None
    assert len(recorder.errors) == 1
    assert isinstance(recorder.errors[0], requests.ConnectionError)
    assert len(recorder.slow) == 1
    assert "SONIC-X" in strip_ansi(recorder.slow[0])
