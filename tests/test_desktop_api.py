from desktop.main import ApiClient


class FakeReply:
    def __init__(self, status, payload=b"", failed=False, error=""):
        self.status = status
        self.payload = payload
        self.failed = failed
        self.message = error

    def attribute(self, _): return self.status
    def readAll(self): return self.payload
    def error(self): return self.failed
    def errorString(self): return self.message
    def deleteLater(self): pass


def test_api_client_returns_json_result():
    client = ApiClient("http://localhost:8000")
    result = []

    client._finished(FakeReply(200, b'{"status":"ok"}'), lambda data, error: result.append((data, error)))

    assert result == [({"status": "ok"}, None)]


def test_api_client_uses_successful_http_status_even_if_qt_flags_reply():
    client = ApiClient("http://localhost:8000")
    result = []

    client._finished(FakeReply(200, b'{"status":"ok"}', True, "Unknown error"), lambda data, error: result.append((data, error)))

    assert result == [({"status": "ok"}, None)]


def test_api_client_surfaces_fastapi_error_detail():
    client = ApiClient("http://localhost:8000")
    result = []

    client._finished(FakeReply(409, '{"detail":"Запись уже существует"}'.encode("utf-8"), True, "Conflict"), lambda data, error: result.append((data, error)))

    assert result == [(None, "Запись уже существует")]


def test_api_client_explains_unavailable_server():
    client = ApiClient("http://127.0.0.1:8000")
    result = []

    client._finished(FakeReply(None, failed=True, error="Connection refused"), lambda data, error: result.append((data, error)))

    assert result[0][0] is None
    assert "FastAPI" in result[0][1]
    assert "http://127.0.0.1:8000" in result[0][1]
    assert "Connection refused" in result[0][1]
