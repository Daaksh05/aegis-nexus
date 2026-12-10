"""Dependency probes used by the readiness endpoint.

Each probe returns a bool rather than raising, so one unreachable backing
service is reported in the response instead of turning into a 500.
"""

import logging
from typing import Annotated

import psycopg
from fastapi import Depends

from app.config import Settings, get_settings
from app.graph.dependencies import get_graph_repository
from app.graph.repository import GraphRepository

logger = logging.getLogger(__name__)


def neo4j_ready(
    repository: Annotated[GraphRepository, Depends(get_graph_repository)],
) -> bool:
    try:
        repository.verify_connectivity()
    except Exception:
        logger.warning("Neo4j readiness probe failed", exc_info=True)
        return False
    return True


def postgres_ready(settings: Annotated[Settings, Depends(get_settings)]) -> bool:
    try:
        with psycopg.connect(
            host=settings.postgres_host,
            port=settings.postgres_port,
            user=settings.postgres_user,
            password=settings.postgres_password,
            dbname=settings.postgres_db,
            connect_timeout=settings.readiness_timeout_seconds,
        ) as connection:
            connection.execute("SELECT 1")
    except Exception:
        logger.warning("Postgres readiness probe failed", exc_info=True)
        return False
    return True
