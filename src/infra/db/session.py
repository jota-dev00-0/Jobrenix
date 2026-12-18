from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from core.config import load_settings


def get_engine(database_url: str | None = None):
    settings = load_settings()
    url = database_url or settings.database_url
    return create_engine(url, pool_pre_ping=True, future=True)


def get_sessionmaker(database_url: str | None = None):
    return sessionmaker(
        bind=get_engine(database_url),
        autoflush=False,
        autocommit=False,
        future=True,
    )


def get_session(database_url: str | None = None) -> Iterator[Session]:
    session_local = get_sessionmaker(database_url)
    session = session_local()
    try:
        yield session
    finally:
        session.close()


def check_database(database_url: str | None = None) -> bool:
    engine = get_engine(database_url)
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        conn.execute(text("SELECT extname FROM pg_extension WHERE extname='vector'"))
    return True
