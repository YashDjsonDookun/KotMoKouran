# Cross-platform testing

Dedicated tests live under `tests/cross_platform/` for behaviors that differ between Windows and Unix.

## What is covered

- **Paths** — Project-relative resolution and SQLite paths with correct separators.  
- **Config** — Loading `configs/app.yaml` from expected roots.  
- **CSV encoding** — UTF-8 read/write for `state/*.csv` sidecars without platform-specific defaults breaking imports.

## Windows notes

- Use **`launch.ps1`** for dev parity with Bash; it spawns `streamlit` and `npm` as separate processes and records PIDs.  
- Prefer **PowerShell** or **cmd** with `py -3.11` when multiple Python installs exist.  
- `Get-NetTCPConnection` drives port warnings; false positives can occur with elevated shells—treat warnings as hints.  
- Line endings: Git `autocrlf` may affect golden files; tests should normalize or compare content agnostically where needed.

## CI recommendation

Run pytest on both `ubuntu-latest` and `windows-latest` if you add GitHub Actions or similar, plus `npm test` on one Node LTS image.

## Local matrix (lightweight)

If you cannot run Windows CI, at least execute `tests/cross_platform/` on your primary OS and skim diffs that touch `pathlib`, CSV writers, or launch scripts—those regress most often across platforms.

## Shell encoding

When piping CSV or JSON on Windows, prefer UTF-8 console code pages or PowerShell `[Console]::OutputEncoding` to match what Python’s `open(..., encoding="utf-8")` expects in tests.

## WSL

When developing under WSL2, bind mounts behave like Linux paths; use `./launch.sh` there instead of mixing Windows Python with Linux repo copies to avoid duplicate virtualenvs.
