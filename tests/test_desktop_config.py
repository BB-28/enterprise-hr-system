import pytest

from desktop.main import get_web_url


def test_desktop_url_uses_configured_port(monkeypatch):
    monkeypatch.delenv("WEB_URL", raising=False)
    monkeypatch.setenv("APP_PORT", "8123")

    assert get_web_url().toString() == "http://127.0.0.1:8123"


def test_desktop_url_can_point_to_another_host(monkeypatch):
    monkeypatch.setenv("WEB_URL", "http://192.168.1.120:8000")

    assert get_web_url().host() == "192.168.1.120"


def test_desktop_rejects_invalid_url(monkeypatch):
    monkeypatch.setenv("WEB_URL", "not-a-url")

    with pytest.raises(ValueError, match="WEB_URL"):
        get_web_url()
