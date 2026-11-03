from __future__ import annotations

from typing import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import AsyncSession

from personal_research.api.config import get_test_postgres_config
from personal_research.api.infrastructure.database.postgresql.client import Postgres, db_client
from personal_research.api.infrastructure.database.common.session import transactional_session


# #
# production & develop

@asynccontextmanager
async def postgresql_transactional_session() -> AsyncIterator[AsyncSession]:
    async with transactional_session(db_client.SessionLocal) as session:
        yield session


async def transactional_session_helper() -> AsyncIterator[AsyncSession]:
    async with postgresql_transactional_session() as session:
        yield session


# #
# test

@asynccontextmanager
async def transactional_test_session_helper() -> AsyncIterator[AsyncSession]:
    Postgres._tables_created = False
    config = get_test_postgres_config()
    admin_client = Postgres(
        config.async_database_url(),
        app_user=config.POSTGRES_APP_USER,
        app_password=config.POSTGRES_APP_PASSWORD,
    )
    app_client = Postgres(config.async_app_database_url())
    await admin_client.create_tables_once_in_process()
    try:
        async with transactional_session(app_client.SessionLocal) as session:
            yield session
    finally:
        await app_client.close()
        await admin_client.delete_tables()
        await admin_client.close()