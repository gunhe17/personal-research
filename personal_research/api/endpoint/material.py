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

from personal_research.api.usecase import material_get
from personal_research.api.usecase import material_update
from personal_research.api.usecase import material_delete


# #
# query


async def get_detail(
    material_id: UUID,
    *,
    behaved=request_account(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    found = await material_get.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=material_get.Input(id=material_id),
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=found.to_dict())


# #
# command


async def put_update(
    material_id: UUID,
    body: dict[str, Any] = Body(default={}),
    *,
    behaved=request_account(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    updated = await material_update.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=material_update.Input(
            id=material_id,
            kind=body.get("kind"),
            title=body.get("title"),
            content=body.get("content"),
        ),
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=updated.to_dict())


async def delete_material(
    material_id: UUID,
    *,
    behaved=request_account(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    deleted = await material_delete.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=material_delete.Input(id=material_id),
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=deleted.to_dict())
