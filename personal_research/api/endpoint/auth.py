from __future__ import annotations

from starlette.responses import JSONResponse

from personal_research.api.config import get_session_config

from personal_research.api.behavior import request
from personal_research.api.behavior import request_account

from personal_research.api.usecase import event_group_open
from personal_research.api.usecase import origin_verify
from personal_research.api.usecase import account_token_verify
from personal_research.api.usecase import event_notify

from personal_research.api.usecase import auth_login
from personal_research.api.usecase import auth_logout
from personal_research.api.usecase import auth_get
from personal_research.api.usecase import auth_update_password


# #
# query

async def get_me(
    *,
    behaved=request_account(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    found = await auth_get.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=auth_get.Input(),
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=found.to_dict())


# #
# command

async def post_login(
    body: auth_login.Input,
    *,
    behaved=request(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    logged_in = await auth_login.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=body,
    )
    response = JSONResponse(status_code=200, content=logged_in.to_dict())
    response.set_cookie(
        key="session",
        value=logged_in.token,
        max_age=get_session_config().SESSION_TTL_DAYS * 86400,
        path="/",
        httponly=True,
        samesite="lax",
    )
    return response


async def post_logout(
    *,
    behaved=request_account(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    logged_out = await auth_logout.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=auth_logout.Input(),
        account_id=behaved.account_id,
        account_token_id=behaved.account_token_id,
    )
    response = JSONResponse(status_code=200, content=logged_out.to_dict())
    response.delete_cookie(
        key="session",
        path="/",
        httponly=True,
        samesite="lax",
    )
    return response


async def post_password(
    body: auth_update_password.Input,
    *,
    behaved=request_account(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    updated = await auth_update_password.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=body,
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=updated.to_dict())
