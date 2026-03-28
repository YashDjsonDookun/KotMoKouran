# ADR-002: SQLite plus CSV for state

## Status

Accepted

## Date

2026-03 (project baseline)

## Context

The workload is moderate: one national source, periodic polls, relational queries for outages and matches, and simple operational history. Hosted Postgres adds cost and ops surface for solo or small deployments. Full-text search and multi-tenant isolation are not first-class requirements yet.

## Decision

Use **SQLite** (`state/kotmokouran.db`) as the system of record with WAL mode and foreign keys. Complement with **append-only CSV** files under `state/` for lightweight audit (e.g. job runs and alert history) that admins can open in spreadsheets or grep.

## Alternatives considered

- **Postgres**: Better for concurrent writers and HA; deferred until scale demands it.
- **JSON files only**: Simple but poor query ergonomics for joins between outages and matches.

## Consequences

- **Positive**: Zero external DB service, easy backup (copy files), fast local dev, fits Docker volume mounts in `docker-compose.yaml`.
- **Negative**: Single-writer semantics; horizontal scaling of API nodes would need a different store or replication strategy.
- **Mitigation**: Document backup of `state/` and `data/`; if traffic grows, migrate curated schema to Postgres using the same logical model.

## Review

Revisit when API replicas exceed one or when long-running analytics queries contend with ingestion writes.
