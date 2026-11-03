from __future__ import annotations

from starlette.responses import JSONResponse

from personal_research.api.behavior import request_account

from personal_research.api.usecase import event_group_open
from personal_research.api.usecase import origin_verify
from personal_research.api.usecase import account_token_verify
from personal_research.api.usecase import event_notify

from personal_research.api.usecase import login_get
from personal_research.api.usecase import login_start
from personal_research.api.usecase import login_submit
from personal_research.api.usecase import login_cancel
from personal_research.api.usecase import login_signout


# #
# query

async def get_login(
    provider: str = "",
    method: str = "plan_key",
    *,
    behaved=request_account(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    found = await login_get.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=login_get.Input(provider=provider, method=method),
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=found.to_dict())


# #
# command

async def post_login(
    body: login_submit.Input,
    *,
    behaved=request_account(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    if body.code is not None:
        submitted = await login_submit.run(
            session=behaved.session,
            event_group_id=behaved.event_group_id,
            input=body,
            account_id=behaved.account_id,
        )
        return JSONResponse(status_code=200, content=submitted.to_dict())

    started = await login_start.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=login_start.Input(provider=body.provider, method=body.method),
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=started.to_dict())


async def delete_login(
    provider: str = "",
    method: str = "plan_key",
    signout: str = "",
    *,
    behaved=request_account(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    if signout:
        signed_out = await login_signout.run(
            session=behaved.session,
            event_group_id=behaved.event_group_id,
            input=login_signout.Input(provider=provider, method=method),
            account_id=behaved.account_id,
        )
        return JSONResponse(status_code=200, content=signed_out.to_dict())

    cancelled = await login_cancel.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=login_cancel.Input(provider=provider, method=method),
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=cancelled.to_dict())
