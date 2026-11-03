from __future__ import annotations

from sqlalchemy import inspect
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from personal_research.api.config import get_postgres_config
from personal_research.api.core.model import Base as CoreBase
from personal_research.api.infrastructure.database.common.client import Database
from personal_research.api.infrastructure.database.postgresql.role import apply_app_role

import personal_research.api.domain  # noqa: F401


# #
# client

class Postgres(Database):
    _tables_created = False

    def __init__(self, url: str, *, app_user: str | None = None, app_password: str | None = None):
        self.database_url = url
        self.app_user = app_user
        self.app_password = app_password
        self.engine: AsyncEngine = create_async_engine(
            self.database_url,
            echo=False,
        )
        self.SessionLocal = async_sessionmaker(
            bind=self.engine,
            class_=AsyncSession,
            autoflush=False,
            expire_on_commit=False,
            autocommit=False,
        )

    # #
    # ddl

    def _create_tables(self, conn):
        inspector = inspect(conn)
        existing = set(inspector.get_table_names())
        model_tables = set(CoreBase.metadata.tables.keys())
        missing = model_tables - existing
        if missing:
            CoreBase.metadata.create_all(conn)
            for t in missing:
                print(f"  + {t}")
        if self.app_user is not None and self.app_password is not None:
            apply_app_role(conn, user=self.app_user, password=self.app_password)
        return len(missing)

    async def create_tables_once_in_process(self):
        if Postgres._tables_created:
            return
        print("Database: create_tables called")
        async with self.engine.begin() as conn:
            created = await conn.run_sync(self._create_tables)
        Postgres._tables_created = True
        print(f"Database: create_tables worked ({created} tables created)")

    async def delete_tables(self):
        async with self.engine.begin() as conn:
            await conn.run_sync(CoreBase.metadata.drop_all)

    async def close(self):
        await self.engine.dispose()


# #
# client

db_client = Postgres(get_postgres_config().async_app_database_url())


# #
# cli

if __name__ == "__main__":
    import asyncio

    async def main():
        config = get_postgres_config()
        admin = Postgres(
            config.async_database_url(),
            app_user=config.POSTGRES_APP_USER,
            app_password=config.POSTGRES_APP_PASSWORD,
        )
        await admin.create_tables_once_in_process()
        await admin.close()

    asyncio.run(main())
