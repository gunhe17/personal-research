from __future__ import annotations

from starlette.responses import JSONResponse

from personal_research.api.behavior import request_account

from personal_research.api.usecase import event_group_open
from personal_research.api.usecase import origin_verify
from personal_research.api.usecase import account_token_verify
from personal_research.api.usecase import event_notify

from personal_research.api.usecase import collect_create
from personal_research.api.usecase import collect_get
from personal_research.api.usecase import collect_search


# #
# query

async def get_jobs(
    *,
    behaved=request_account(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    found = await collect_search.run(
        session=behaved.session,
        input=collect_search.Input(),
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=found.to_dict())


async def get_job(
    id: str,
    *,
    behaved=request_account(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    found = await collect_get.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=collect_get.Input(id=id),
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=found.to_dict())


# #
# command

async def post_job(
    body: collect_create.Input,
    *,
    behaved=request_account(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    created = await collect_create.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=body,
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=created.to_dict())
