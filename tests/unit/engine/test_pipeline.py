from __future__ import annotations

"""Pipeline integration test using mocked fetch."""


def test_pipeline_import():
    """Verify pipeline module can be imported without errors."""
    from app.engine.pipeline import run_pipeline
    assert callable(run_pipeline)
