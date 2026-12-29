from conftest import FakeCookie, FakeResponse, load_program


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


class CertSocket:
    def __init__(self):
        self.cert = {"issuer": "Test CA", "subject": "example.com"}

    def settimeout(self, value):
        pass

    def connect(self, address):
        return None

    def getpeercert(self):
        return self.cert

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class CertContext:
    def wrap_socket(self, sock, server_hostname=None):
        return CertSocket()


def _loaded():
    return load_program("Website-Info-Scanner.py", inputs=["example.com"])


def test_website_url_scheme_is_added_only_when_missing(capsys):
    ns = _loaded()
    assert ns["WebsiteFoundUrl"]("example.com") == "https://example.com"
    assert ns["WebsiteFoundUrl"]("http://example.com") == "http://example.com"
    assert "Website: https://example.com" in capsys.readouterr().out


def test_domain_extraction(capsys):
    ns = _loaded()
    assert ns["WebsiteDomain"]("https://example.com:8443/login") == "example.com:8443"
    assert "Domain: example.com:8443" in capsys.readouterr().out


def test_ip_resolution_and_errors(capsys):
    ns = _loaded()
    ns["socket"].gethostbyname = lambda domain: "93.184.216.34"
    assert ns["WebsiteIp"]("example.com") == "93.184.216.34"
    assert "IP: 93.184.216.34" in capsys.readouterr().out

    def unresolved(domain):
        raise ns["socket"].gaierror("unknown host")

    ns["socket"].gethostbyname = unresolved
    assert ns["WebsiteIp"]("nope.invalid") == "None"
    assert capsys.readouterr().out == ""


def test_ip_type_and_secure_flags(capsys):
    ns = _loaded()
    ns["IpType"]("1.2.3.4")
    ns["IpType"]("::1")
    ns["IpType"]("None")
    ns["WebsiteSecure"]("https://example.com")
    ns["WebsiteSecure"]("http://example.com")
    output = capsys.readouterr().out
    assert "IP Type: ipv4" in output
    assert "IP Type: ipv6" in output
    assert "Secure: True" in output
    assert "Secure: False" in output


def test_status_code_falls_back_to_404_on_request_error(capsys):
    ns = _loaded()
    ns["requests"].get = lambda *args, **kwargs: FakeResponse(200)
    ns["WebsiteStatus"]("https://example.com")
    assert "Status Code: 200" in capsys.readouterr().out

    error_class = ns["requests"].RequestException

    def failing_get(*args, **kwargs):
        raise error_class("timeout")

    ns["requests"].get = failing_get
    ns["WebsiteStatus"]("https://example.com")
    assert "Status Code: 404" in capsys.readouterr().out


def test_ip_info_prints_returned_keys(capsys):
    ns = _loaded()
    ns["requests"].get = lambda *args, **kwargs: JsonResponse({
        "country": "US",
        "hostname": "example.com",
        "org": "Example Org",
        "asn": "AS64500",
    })

    ns["IpInfo"]("93.184.216.34")

    output = capsys.readouterr().out
    assert "Host Country: US" in output
    assert "Host Hostname: example.com" in output
    assert "Host Org: Example Org" in output
    assert "Host Asn: AS64500" in output
    assert "Host Isp" not in output


def test_reverse_dns(capsys):
    ns = _loaded()
    ns["socket"].gethostbyaddr = lambda ip: ("example.com", [], [ip])
    ns["IpDns"]("93.184.216.34")
    assert "Host DNS: example.com" in capsys.readouterr().out

    def failing_lookup(ip):
        raise OSError("no ptr")

    ns["socket"].gethostbyaddr = failing_lookup
    ns["IpDns"]("93.184.216.34")
    assert capsys.readouterr().out == ""


def test_open_ports_use_protocol_map(capsys):
    ns = _loaded()
    ns["socket"].socket = lambda *args, **kwargs: FakeSocket({80, 3306})

    ns["WebsitePort"]("93.184.216.34")

    output = capsys.readouterr().out
    assert "Port: 80" in output
    assert "Protocol: HTTP" in output
    assert "Port: 3306" in output
    assert "Protocol: MySQL" in output
    assert "Port: 22" not in output


def test_http_headers_are_printed(capsys):
    ns = _loaded()
    ns["requests"].get = lambda *args, **kwargs: FakeResponse(200, headers={"Server": "nginx", "X-Powered-By": "PHP"})

    ns["HttpHeaders"]("https://example.com")

    output = capsys.readouterr().out
    assert "HTTP Header: Server" in output
    assert "Value: nginx" in output
    assert "X-Powered-By" in output


def test_security_headers_mark_present_and_missing(capsys):
    ns = _loaded()
    ns["requests"].get = lambda *args, **kwargs: FakeResponse(200, headers={"X-Frame-Options": "DENY"})

    ns["CheckSecurityHeaders"]("https://example.com")

    output = capsys.readouterr().out
    assert "Security Header: X-Frame-Options" in output
    assert "Missing Header: Content-Security-Policy" in output
    assert "Missing Header: Strict-Transport-Security" in output


def test_cookie_flags_are_reported(capsys):
    ns = _loaded()
    ns["requests"].get = lambda *args, **kwargs: FakeResponse(cookies=[
        FakeCookie("session_id", secure=True, httponly=True),
        FakeCookie("theme", secure=False, httponly=False),
    ])

    ns["AnalyzeCookies"]("https://example.com")

    output = capsys.readouterr().out
    assert "Cookie: session_id" in output
    assert "Secure: Secure" in output
    assert "HttpOnly: HttpOnly" in output
    assert "Cookie: theme" in output
    assert "Secure: Not Secure" in output
    assert "HttpOnly: Not HttpOnly" in output


def test_ssl_certificate_entries_are_printed(capsys):
    ns = _loaded()
    ns["socket"].socket = lambda *args, **kwargs: CertSocket()
    ns["ssl"].create_default_context = lambda: CertContext()

    ns["CheckSslCertificate"]("https://example.com")

    output = capsys.readouterr().out
    assert "SSL Certificate Key: issuer" in output
    assert "Value: Test CA" in output
    assert "SSL Certificate Key: subject" in output
