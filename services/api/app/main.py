"""FastAPI application entry point."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from neo4j.exceptions import DriverError, Neo4jError, ServiceUnavailable, SessionExpired
from pydantic import BaseModel

from app.graph.repository import GraphRepository
from app.graph.routes import router as graph_router
from app.health import neo4j_ready, postgres_ready

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    # The driver connects lazily, so startup succeeds even while Neo4j is still booting;
    # /ready is what reports whether the graph is actually reachable.
    repository = GraphRepository()
    application.state.graph_repository = repository
    try:
        yield
    finally:
        repository.close()


app = FastAPI(title="AEGIS Nexus API", version="0.1.0", lifespan=lifespan)
app.include_router(graph_router)


async def handle_graph_error(request: Request, exc: Exception) -> JSONResponse:
    # Driver messages can contain hostnames and credentials: log them, never return them.
    if isinstance(exc, ServiceUnavailable | SessionExpired):
        status_code, detail = 503, "Graph database is unavailable"
    else:
        status_code, detail = 500, "Graph database error"
    logger.error("%s: %s", detail, exc, exc_info=exc)
    return JSONResponse(status_code=status_code, content={"detail": detail})


app.add_exception_handler(DriverError, handle_graph_error)
app.add_exception_handler(Neo4jError, handle_graph_error)


class LiveResponse(BaseModel):
    status: Literal["ok"]


class ReadyResponse(BaseModel):
    status: Literal["ready", "not_ready"]
    services: dict[str, bool]


@app.get("/health", response_model=LiveResponse)
def health() -> LiveResponse:
    """Liveness: the process is up. Does not touch backing services."""
    return LiveResponse(status="ok")


@app.get(
    "/ready",
    response_model=ReadyResponse,
    responses={503: {"model": ReadyResponse, "description": "A backing service is down."}},
)
def ready(
    neo4j: Annotated[bool, Depends(neo4j_ready)],
    postgres: Annotated[bool, Depends(postgres_ready)],
) -> JSONResponse:
    services = {"neo4j": neo4j, "postgres": postgres}
    is_ready = all(services.values())
    body = ReadyResponse(status="ready" if is_ready else "not_ready", services=services)
    return JSONResponse(status_code=200 if is_ready else 503, content=body.model_dump())
