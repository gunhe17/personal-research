from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import Body
from starlette.responses import JSONResponse

from personal_research.api.behavior import request_account

from personal_research.api.usecase import event_group_open
from personal_research.api.usecase import origin_verify
from personal_research.api.usecase import account_token_verify
from personal_research.api.usecase import event_notify

from personal_research.api.usecase import space_search
from personal_research.api.usecase import space_get
from personal_research.api.usecase import space_create
from personal_research.api.usecase import space_update
from personal_research.api.usecase import space_delete
from personal_research.api.usecase import material_create


# #
# query


async def get_search(
    *,
    behaved=request_account(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    found = await space_search.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=space_search.Input(),
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=found.to_dict())


async def get_detail(
    space_id: UUID,
    *,
    behaved=request_account(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    found = await space_get.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=space_get.Input(id=space_id),
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=found.to_dict())


# #
# command


async def post_create(
    body: dict[str, Any] = Body(default={}),
    *,
    behaved=request_account(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    created = await space_create.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=space_create.Input(
            title=body.get("title"),
            purpose=body.get("purpose"),
        ),
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=created.to_dict())


async def put_update(
    space_id: UUID,
    body: dict[str, Any] = Body(default={}),
    *,
    behaved=request_account(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    updated = await space_update.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=space_update.Input(
            id=space_id,
            title=body.get("title"),
            purpose=body.get("purpose"),
        ),
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=updated.to_dict())


async def delete_space(
    space_id: UUID,
    *,
    behaved=request_account(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    deleted = await space_delete.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=space_delete.Input(id=space_id),
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=deleted.to_dict())


async def post_material(
    space_id: UUID,
    body: dict[str, Any] = Body(default={}),
    *,
    behaved=request_account(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    created = await material_create.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=material_create.Input(
            space_id=space_id,
            kind=body.get("kind"),
            title=body.get("title"),
            content=body.get("content"),
        ),
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=created.to_dict())
