from __future__ import annotations

from typing import Any
from uuid import UUID

from pydantic import BaseModel
from starlette.responses import JSONResponse

from personal_research.api.behavior import request_account

from personal_research.api.usecase import event_group_open
from personal_research.api.usecase import origin_verify
from personal_research.api.usecase import account_token_verify
from personal_research.api.usecase import event_notify

from personal_research.api.usecase import trash_search
from personal_research.api.usecase import trash_restore


# #
# body

class RestoreBody(BaseModel):
    kind: Any = None
    domain: Any = None
    id: UUID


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
    found = await trash_search.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=trash_search.Input(),
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=found.to_dict())


# #
# command


async def post_restore(
    body: RestoreBody,
    *,
    behaved=request_account(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    restored = await trash_restore.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=trash_restore.Input(
            kind=body.kind,
            domain=body.domain,
            id=body.id,
        ),
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=restored.to_dict())
