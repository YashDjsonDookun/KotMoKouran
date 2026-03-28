from __future__ import annotations

import typer

from app.core.logging import setup_logging

main = typer.Typer(name="kotmokouran", help="KotMoKouran CLI")


@main.command()
def fetch(
    source: str = typer.Argument("ceb", help="Source adapter to fetch from"),
):
    """Fetch and parse outage data from a source."""
    setup_logging()
    from app.core.logging import get_logger

    logger = get_logger("cli")

    if source == "ceb":
        from app.adapters.ceb.fetcher import fetch_ceb_page
        from app.adapters.ceb.parser import parse_ceb_html
        from app.adapters.ceb.normalizer import normalize_candidates

        logger.info("cli_fetch_start", source=source)
        result = fetch_ceb_page()
        if not result.ok:
            logger.error("fetch_failed", error=result.error)
            raise typer.Exit(1)

        candidates = parse_ceb_html(result.html)
        events = normalize_candidates(candidates)
        logger.info("cli_fetch_complete", events=len(events))
        typer.echo(f"Fetched and parsed {len(events)} outage events.")
    else:
        typer.echo(f"Unknown source: {source}", err=True)
        raise typer.Exit(1)


@main.command()
def pipeline(
    source: str = typer.Argument("ceb", help="Source adapter"),
):
    """Run the full pipeline: fetch, parse, dedup, match, alert."""
    setup_logging()
    from app.engine.pipeline import run_pipeline

    run_pipeline(source)
    typer.echo("Pipeline complete.")


@main.command()
def init_db():
    """Initialize the SQLite database."""
    setup_logging()
    from app.core.db import init_db as _init_db

    _init_db()
    typer.echo("Database initialized.")


@main.command()
def serve():
    """Start the FastAPI server."""
    import uvicorn
    from app.core.config import get_settings

    settings = get_settings()
    uvicorn.run(
        "app.api.main:app",
        host=settings.api.host,
        port=settings.api.port,
        reload=settings.app.debug,
    )


if __name__ == "__main__":
    main()
