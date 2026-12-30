"""Download sessions and error reporting (no network needed)."""
import ssl

import pytest
import requests

from src import downloader_v2, net
from src.downloader_v2 import PoliteDownloader


@pytest.fixture
def downloader(tmp_path, monkeypatch):
    monkeypatch.setattr(downloader_v2, "STATE_FILE", tmp_path / "state.json")
    monkeypatch.setattr(downloader_v2.time, "sleep", lambda _s: None)
    dl = PoliteDownloader(tmp_path / "tiles")
    dl._polite_wait = lambda: None
    dl.messages = []
    dl.on_progress = dl.messages.append
    return dl


def test_session_adds_system_certificates_and_still_verifies():
    session = net.new_session()
    context = session.get_adapter("https://example.org").poolmanager \
        .connection_pool_kw["ssl_context"]
    assert context.verify_mode == ssl.CERT_REQUIRED
    assert context.check_hostname
    assert session.verify is True


def test_downloader_uses_that_session(downloader):
    assert isinstance(downloader.session.get_adapter("https://example.org"),
                      net.SystemCertAdapter)


def test_certificate_error_is_reported_once_and_not_retried(downloader, monkeypatch):
    calls = []

    def refuse(url, **_kwargs):
        calls.append(url)
        raise requests.exceptions.SSLError("bad certificate")

    monkeypatch.setattr(downloader.session, "get", refuse)
    assert downloader._get("https://example.org/a") is None
    assert downloader._get("https://example.org/b") is None
    assert len(calls) == 2
    assert downloader.messages == [
        "Cannot download from example.org: certificate not trusted"]


def test_other_errors_are_retried(downloader, monkeypatch):
    calls = []

    def fail(url, **_kwargs):
        calls.append(url)
        raise requests.exceptions.ConnectionError("down")

    monkeypatch.setattr(downloader.session, "get", fail)
    assert downloader._get("https://example.org/a") is None
    assert len(calls) == 4
    assert "ConnectionError" in downloader.messages[0]


def test_smoke_test_does_not_count_rejected_images(downloader, monkeypatch, tmp_path):
    results = iter([True, "fetch_fail", "dup"])
    monkeypatch.setattr(downloader, "_fetch_openverse_ids",
                        lambda _n: [("u1", "1"), ("u2", "2"), ("u3", "3")])
    monkeypatch.setattr(downloader, "_download_and_save", lambda _u, _i: next(results))
    assert downloader.test_download(tmp_path / "test") == 1
