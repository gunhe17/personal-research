from __future__ import annotations

import contextlib
import types

import httpx
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from personal_research.api.infrastructure.database.postgresql import session as session_module
from personal_research.api.infrastructure.database.postgresql.session import postgresql_transactional_session


# #
# assert

async def expect_raises(exc_type, awaitable):
    try:
        await awaitable
    except exc_type:
        return
    except Exception as e:
        raise AssertionError(f"expected {exc_type.__name__}, got {type(e).__name__}: {e}")
    raise AssertionError(f"expected {exc_type.__name__}, nothing raised")


# #
# database

@contextlib.contextmanager
def app_db(session):
    original = session_module.db_client
    session_module.db_client = types.SimpleNamespace(
        SessionLocal=async_sessionmaker(bind=session.bind, class_=AsyncSession, expire_on_commit=False),
    )
    try:
        yield
    finally:
        session_module.db_client = original


@contextlib.asynccontextmanager
async def committed():
    async with postgresql_transactional_session() as session:
        yield session


# #
# http

@contextlib.asynccontextmanager
async def client(session, *, host: str = "test"):
    from personal_research.api.bin.server import app

    with app_db(session):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url=f"http://{host}",
        ) as http:
            yield http
