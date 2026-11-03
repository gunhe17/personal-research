from __future__ import annotations

from uuid import UUID

from starlette.responses import JSONResponse

from personal_research.api.behavior import request_admin

from personal_research.api.usecase import event_group_open
from personal_research.api.usecase import origin_verify
from personal_research.api.usecase import account_token_verify
from personal_research.api.usecase import account_verify_admin
from personal_research.api.usecase import event_notify

from personal_research.api.usecase import user_search
from personal_research.api.usecase import user_search_deleted
from personal_research.api.usecase import user_create
from personal_research.api.usecase import user_delete
from personal_research.api.usecase import user_restore


# #
# query

async def get_users(
    *,
    behaved=request_admin(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        account_verify=account_verify_admin.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    found = await user_search.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=user_search.Input(),
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=found.to_dict())


async def get_deleted(
    *,
    behaved=request_admin(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        account_verify=account_verify_admin.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    found = await user_search_deleted.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=user_search_deleted.Input(),
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=found.to_dict())


# #
# command

async def post_create(
    body: user_create.Input,
    *,
    behaved=request_admin(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        account_verify=account_verify_admin.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    created = await user_create.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=body,
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=created.to_dict())


async def post_restore(
    id: UUID,
    *,
    behaved=request_admin(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        account_verify=account_verify_admin.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    restored = await user_restore.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=user_restore.Input(id=id),
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=restored.to_dict())


async def delete_user(
    id: UUID,
    *,
    behaved=request_admin(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        account_verify=account_verify_admin.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    deleted = await user_delete.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=user_delete.Input(id=id),
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=deleted.to_dict())
