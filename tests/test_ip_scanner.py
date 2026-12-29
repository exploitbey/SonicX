from types import SimpleNamespace

from conftest import load_program


class FakeSocket:
    def __init__(self, open_ports):
        self.open_ports = open_ports

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def settimeout(self, value):
        pass

    def connect_ex(self, address):
        return 0 if address[1] in self.open_ports else 111


class JsonResponse:
    def __init__(self, payload):
        self.payload = payload

    def json(self):
        return self.payload


class FakeSslSocket:
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def getpeercert(self):
        return {"subject": "CN=example.com"}


class FakeContext:
    def wrap_socket(self, sock, server_hostname=None):
        return FakeSslSocket()


def test_ip_type_detection(capsys):
    ns = load_program("Ip-Scanner.py")

    ns["IpType"]("8.8.8.8")
    ns["IpType"]("2001:4860:4860::8888")
    ns["IpType"]("localhost")

    output = capsys.readouterr().out
    assert "IP Type: ipv4" in output
    assert "IP Type: ipv6" in output
    assert "IP Type: Unknown" in output


def test_ping_result_comes_from_subprocess_return_code(capsys):
    ns = load_program("Ip-Scanner.py")
    ns["subprocess"] = SimpleNamespace(run=lambda *args, **kwargs: SimpleNamespace(returncode=0))
    ns["IpPing"]("127.0.0.1")
    assert "Ping: Succeed" in capsys.readouterr().out

    ns["subprocess"] = SimpleNamespace(run=lambda *args, **kwargs: SimpleNamespace(returncode=1))
    ns["IpPing"]("127.0.0.1")
    assert "Ping: Fail" in capsys.readouterr().out

    def broken_run(*args, **kwargs):
        raise OSError("ping not found")

    ns["subprocess"] = SimpleNamespace(run=broken_run)
    ns["IpPing"]("127.0.0.1")
    assert "Ping: Fail" in capsys.readouterr().out


def test_ip_port_lists_open_ports_with_protocol(capsys):
    ns = load_program("Ip-Scanner.py")
    ns["socket"].socket = lambda *args, **kwargs: FakeSocket({22, 443})

    ns["IpPort"]("127.0.0.1")

    output = capsys.readouterr().out
    assert "Port: 22" in output
    assert "Protocol: SSH" in output
    assert "Port: 443" in output
    assert "Protocol: HTTPS" in output
    assert "Port: 80" not in output


def test_dns_reverse_lookup(capsys):
    ns = load_program("Ip-Scanner.py")
    ns["socket"].gethostbyaddr = lambda ip: ("example.com", [], ["93.184.216.34"])
    ns["IpDns"]("93.184.216.34")
    assert "DNS: example.com" in capsys.readouterr().out

    def fail_lookup(ip):
        raise ns["socket"].gaierror("no name")

    ns["socket"].gethostbyaddr = fail_lookup
    ns["IpDns"]("93.184.216.34")
    assert capsys.readouterr().out == ""


def test_host_info_prints_available_fields(capsys):
    ns = load_program("Ip-Scanner.py")
    ns["requests"].get = lambda url: JsonResponse({
        "country": "TR",
        "hostname": "dns.google",
        "org": "AS15169 Google LLC",
        "asn": "AS15169",
    })

    ns["IpHostInfo"]("8.8.8.8")

    output = capsys.readouterr().out
    assert "Host Country: TR" in output
    assert "Host Name: dns.google" in output
    assert "Host ISP: AS15169 Google LLC" in output
    assert "Host AS: AS15169" in output


def test_host_info_skips_missing_fields(capsys):
    ns = load_program("Ip-Scanner.py")
    ns["requests"].get = lambda url: JsonResponse({})

    ns["IpHostInfo"]("8.8.8.8")

    assert capsys.readouterr().out == ""


def test_host_info_handles_request_failure(capsys):
    ns = load_program("Ip-Scanner.py")
    error_class = ns["requests"].RequestException

    def failing_get(url):
        raise error_class("network down")

    ns["requests"].get = failing_get
    ns["IpHostInfo"]("8.8.8.8")

    assert capsys.readouterr().out == ""


def test_ssl_certificate_check_prints_certificate(capsys, monkeypatch):
    ns = load_program("Ip-Scanner.py")
    ns["ssl"].create_default_context = lambda: FakeContext()
    ns["socket"].create_connection = lambda address, timeout=None: FakeSocket(set())

    ns["SslCertificateCheck"]("example.com")

    output = capsys.readouterr().out
    assert "SSL Certificate:" in output
    assert "CN=example.com" in output
