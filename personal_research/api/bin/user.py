from __future__ import annotations

import argparse
import asyncio
import getpass
import sys
from uuid import uuid4

from personal_research.api.config import get_postgres_config
from personal_research.api.core.exception import ClientError as CoreClientError

from personal_research.api.usecase import user_search
from personal_research.api.usecase import user_create_admin
from personal_research.api.usecase import user_reset

from personal_research.api.infrastructure.database.postgresql.client import Postgres
from personal_research.api.infrastructure.database.postgresql.client import db_client
from personal_research.api.infrastructure.database.common.session import transactional_session


# #
# cli

def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="user.py")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="계정 목록")
    add = commands.add_parser("add", help="관리자 계정을 만든다. 일반 사용자는 화면에서 관리자가 추가한다")
    add.add_argument("email")
    add.add_argument("--name", default="")
    reset = commands.add_parser("reset", help="비밀번호를 바꾸고 로그인을 모두 끊는다")
    reset.add_argument("email")
    return parser.parse_args()


async def _schema() -> None:
    config = get_postgres_config()
    admin = Postgres(
        config.async_database_url(),
        app_user=config.POSTGRES_APP_USER,
        app_password=config.POSTGRES_APP_PASSWORD,
    )
    await admin.create_tables_once_in_process()
    await admin.close()


async def _main() -> None:
    args = _parse_args()
    await _schema()

    # list
    if args.command == "list":
        async with transactional_session(db_client.SessionLocal) as session:
            found = await user_search.run(
                session=session,
                event_group_id=uuid4(),
                input=user_search.Input(),
            )
        for account in found.data["items"]:
            print(f"{account['email']}\t{account['name']}\t{account['role']}\t{account['created_at']}")
        return

    # password
    password = getpass.getpass("비밀번호: ")
    if getpass.getpass("한 번 더: ") != password:
        sys.exit("비밀번호가 서로 다릅니다.")

    # command
    try:
        async with transactional_session(db_client.SessionLocal) as session:
            if args.command == "add":
                created = await user_create_admin.run(
                    session=session,
                    event_group_id=uuid4(),
                    input=user_create_admin.Input(email=args.email, name=args.name, password=password),
                )
                print(f"만들었습니다: {created.data['email']}")
            else:
                await user_reset.run(
                    session=session,
                    event_group_id=uuid4(),
                    input=user_reset.Input(email=args.email, password=password),
                )
                print(f"바꿨습니다: {args.email.strip().lower()}")

    except CoreClientError as error:
        sys.exit(error.message)


if __name__ == "__main__":
    asyncio.run(_main())
