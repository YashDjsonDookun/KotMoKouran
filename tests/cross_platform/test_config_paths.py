from __future__ import annotations

from pathlib import Path, PurePosixPath, PureWindowsPath

from app.core.config import Settings


def test_data_paths_valid_on_posix():
    s = Settings()
    for key, val in s.paths.model_dump().items():
        p = PurePosixPath(val)
        assert str(p) == val.replace("\\", "/")


def test_data_paths_valid_on_windows():
    s = Settings()
    for key, val in s.paths.model_dump().items():
        p = PureWindowsPath(val)
        assert p.parts  # no empty paths


def test_db_file_has_extension():
    s = Settings()
    assert s.paths.db_file.endswith(".db")
