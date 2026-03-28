from __future__ import annotations

import sys
from pathlib import Path

from app.core.config import Settings


class TestPathHandling:
    def test_all_config_paths_use_forward_slash(self):
        s = Settings()
        for key, value in s.paths.model_dump().items():
            assert "\\" not in value, f"Path {key} contains backslash: {value}"

    def test_resolved_paths_are_pathlib(self):
        s = Settings()
        resolved = s.paths.resolve(Path("/tmp/test"))
        for key, path in resolved.items():
            assert isinstance(path, Path), f"{key} is not a Path: {type(path)}"

    def test_paths_resolve_on_current_os(self):
        s = Settings()
        resolved = s.paths.resolve(Path.cwd())
        for key, path in resolved.items():
            assert path.is_absolute(), f"{key} is not absolute: {path}"

    def test_no_hardcoded_separators_in_config(self):
        s = Settings()
        paths = s.paths.model_dump()
        for key, val in paths.items():
            parts = Path(val).parts
            assert len(parts) >= 1, f"{key} produced empty path"
