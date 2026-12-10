# AEGIS Nexus API

FastAPI service over the Neo4j dependency graph (with Postgres alongside).

## Endpoints

| Method | Path                      | Purpose                                                                                                                                                                                |
| ------ | ------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| GET    | `/health`                 | Liveness. `200 {"status":"ok"}` whenever the process is up; touches no backing service.                                                                                                |
| GET    | `/ready`                  | Readiness. Probes Neo4j and Postgres; `200` when both answer, otherwise `503` with per-service booleans.                                                                               |
| GET    | `/nodes/{node_id}/impact` | Distinct dependents of a node with every path back to it (node IDs, edge types, edge criticality). `max_depth` is 1–10, default 10. Unknown node → `404`; invalid `max_depth` → `422`. |
| GET    | `/docs`                   | Interactive OpenAPI docs.                                                                                                                                                              |

Graph driver failures never leak driver messages to clients: a lost connection
returns `503 {"detail":"Graph database is unavailable"}`, any other driver error
returns `500 {"detail":"Graph database error"}`, and the full error is logged.

## Configuration

Read from environment variables (or a `.env` in the working directory):
`NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT`,
`POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `READINESS_TIMEOUT_SECONDS`.
See `app/config.py` for defaults.

## Run the full stack

From the repository root:

```bash
cp .env.example .env        # then replace the change-me values
make up                     # postgres + neo4j + api, built from this directory
curl localhost:8000/ready
```

## Develop and test locally (Python 3.12)

```bash
cd services/api
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -r requirements-dev.txt
.venv/bin/ruff check . && .venv/bin/ruff format --check . && .venv/bin/mypy app tests
.venv/bin/pytest            # Neo4j tests skip if no database is reachable
```

To run the Neo4j integration tests, start the stack (`make up`) and use
`make test-graph` from the repository root, which loads `.env` first.
