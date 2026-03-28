from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from app.core.config import load_settings, Settings


def test_default_settings():
    s = Settings()
    assert s.app.name == "KotMoKouran"
    assert s.app.timezone == "Indian/Mauritius"
    assert s.paths.db_file == "state/kotmokouran.db"


def test_load_from_yaml(tmp_path):
    config = {
        "app": {"name": "TestApp", "debug": True},
        "fetch": {"timeout_seconds": 60},
    }
    config_path = tmp_path / "app.yaml"
    config_path.write_text(yaml.dump(config))

    s = load_settings(config_path)
    assert s.app.name == "TestApp"
    assert s.app.debug is True
    assert s.fetch.timeout_seconds == 60
    assert s.matching.fuzzy_threshold == 70  # default preserved


def test_load_missing_file():
    s = load_settings("/nonexistent/path.yaml")
    assert s.app.name == "KotMoKouran"


def test_resolve_paths():
    s = Settings()
    root = Path("/tmp/test")
    resolved = s.paths.resolve(root)
    assert resolved["data_raw"] == root / "data/raw"
    assert resolved["db_file"] == root / "state/kotmokouran.db"
