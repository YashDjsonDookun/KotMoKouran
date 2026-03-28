from __future__ import annotations

import pytest
import respx
import httpx

from app.adapters.ceb.fetcher import fetch_ceb_page, CEB_URL


@respx.mock
def test_successful_fetch(tmp_path, monkeypatch):
    monkeypatch.setattr("app.adapters.ceb.fetcher.get_settings", _mock_settings(tmp_path))

    respx.get(CEB_URL).mock(return_value=httpx.Response(200, text="<html>test</html>"))
    result = fetch_ceb_page()

    assert result.ok
    assert result.http_status == 200
    assert result.html == "<html>test</html>"
    assert result.content_hash != ""
    assert result.duration_ms >= 0


@respx.mock
def test_failed_fetch_returns_error(tmp_path, monkeypatch):
    monkeypatch.setattr("app.adapters.ceb.fetcher.get_settings", _mock_settings(tmp_path))
    monkeypatch.setattr("app.adapters.ceb.fetcher._http_get", _raise_error)

    result = fetch_ceb_page()
    assert not result.ok
    assert result.error != ""


@respx.mock
def test_snapshot_saved_to_disk(tmp_path, monkeypatch):
    monkeypatch.setattr("app.adapters.ceb.fetcher.get_settings", _mock_settings(tmp_path))
    respx.get(CEB_URL).mock(return_value=httpx.Response(200, text="<html>saved</html>"))

    result = fetch_ceb_page()
    assert result.ok
    raw_files = list((tmp_path / "data" / "raw").rglob("*.html"))
    assert len(raw_files) == 1
    assert raw_files[0].read_text() == "<html>saved</html>"


def _mock_settings(tmp_path):
    from app.core.config import Settings

    def factory():
        s = Settings()
        s.paths.data_raw = "data/raw"
        s.paths.state_dir = "state"
        object.__setattr__(s, '_project_root', tmp_path)
        return s

    return factory


def _raise_error(*args, **kwargs):
    raise httpx.TransportError("connection failed")
