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

    def connect(self, address):
        raise OSError("connection refused")

    def send(self, data):
        return len(data)

    def recv(self, size):
        return b""


def test_port_scanner_reports_open_ports_and_protocol(capsys):
    ns = load_program("Ip-Port-Scanner.py")
    ns["socket"].socket = lambda *args, **kwargs: FakeSocket({80, 9999})

    ns["PortScanner"]("127.0.0.1")

    output = capsys.readouterr().out
    assert "Port: 80" in output
    assert "Protocol: HTTP" in output
    assert "Port: 9999" in output
    assert "Protocol: Unknown" in output
    assert "Port: 22" not in output


def test_port_scanner_ignores_closed_ports(capsys):
    ns = load_program("Ip-Port-Scanner.py")
    ns["socket"].socket = lambda *args, **kwargs: FakeSocket(set())

    ns["PortScanner"]("127.0.0.1")

    assert capsys.readouterr().out == ""
