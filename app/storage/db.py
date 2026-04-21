from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker, create_async_engine


def create_engine_and_session(db_url: str) -> tuple[AsyncEngine, async_sessionmaker]:
    engine = create_async_engine(db_url, future=True)
    return engine, async_sessionmaker(engine, expire_on_commit=False)
