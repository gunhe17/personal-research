from __future__ import annotations

from starlette.responses import JSONResponse

from personal_research.api.behavior import request_account

from personal_research.api.usecase import event_group_open
from personal_research.api.usecase import origin_verify
from personal_research.api.usecase import account_token_verify
from personal_research.api.usecase import event_notify

from personal_research.api.usecase import setting_get
from personal_research.api.usecase import setting_put


# #
# query

async def get_settings(
    *,
    behaved=request_account(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    found = await setting_get.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=setting_get.Input(),
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=found.to_dict())


# #
# command

async def put_settings(
    body: setting_put.Input,
    *,
    behaved=request_account(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    put = await setting_put.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=body,
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=put.to_dict())
