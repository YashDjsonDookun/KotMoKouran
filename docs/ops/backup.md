# Backup strategy

KotMoKouran state is **file-centric**. Back up the directories the runtime writes to.

## Critical paths

| Path | Contents |
|------|----------|
| `state/kotmokouran.db` | SQLite database (WAL mode may create `-wal`/`-shm` siblings—copy all three together while quiesced or use SQLite backup API) |
| `state/*.csv` | Job and alert history append-only files |
| `data/raw/` | Legal and operational evidence of fetched HTML |
| `configs/` | Active `app.yaml` (and secrets if you store them here—prefer env) |
| `logs/` | Optional log retention |

## Recommended practice

1. **Stop** scheduler writes or use SQLite `VACUUM INTO` / online backup during low traffic.  
2. **Snapshot** `state/` and `data/` to object storage or tape with dated archives.  
3. **Test restore** on a spare machine: copy files, run `docker compose` or `launch.sh dev`, verify `/health` and row counts.

## Docker

Volumes in `docker-compose.yaml` map host `./state` and `./data`; back up the host paths, not only container layers.

## Retention

Raw HTML grows with poll frequency; prune old `data/raw/ceb/<date>/` trees according to compliance needs after you no longer need forensic replay.

## Restore drill

Quarterly, restore a backup copy into a temp directory, point `paths.db_file` or `KOTMOKOURAN` config at it, and run `pytest tests/integration -q` to ensure the bundle is readable end-to-end.
