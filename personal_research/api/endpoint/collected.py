from __future__ import annotations

from starlette.responses import JSONResponse, Response

from personal_research.api.behavior import request_account
from personal_research.api.behavior import request_shared

from personal_research.api.usecase import event_group_open
from personal_research.api.usecase import origin_verify
from personal_research.api.usecase import account_token_verify
from personal_research.api.usecase import account_token_verify_shared
from personal_research.api.usecase import event_notify

from personal_research.api.usecase import collected_get
from personal_research.api.usecase import collected_get_only_meta
from personal_research.api.usecase import collected_get_only_tree
from personal_research.api.usecase import collected_search


# #
# query

async def get_tree(
    *,
    behaved=request_shared(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify_shared.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    found = await collected_get_only_tree.run(
        session=behaved.session,
        input=collected_get_only_tree.Input(),
    )
    return JSONResponse(status_code=200, content=found.to_dict())


async def get_file(
    id: str = "",
    language: str = "eng",
    *,
    behaved=request_shared(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify_shared.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    found = await collected_get.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=collected_get.Input(id=id, language=language),
    )
    return JSONResponse(status_code=200, content=found.to_dict())


async def get_raw(
    id: str = "",
    language: str = "eng",
    *,
    behaved=request_account(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        event_notify=event_notify.run,
    ),
) -> Response:
    found = await collected_get.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=collected_get.Input(id=id, language=language),
        account_id=behaved.account_id,
    )
    return Response(
        content=found.data["content"],
        media_type=(
            "text/html; charset=utf-8" if found.data["path"].endswith(".html") else "text/plain; charset=utf-8"
        ),
        headers={"Content-Security-Policy": "sandbox allow-scripts allow-popups"},
    )


async def get_meta(
    id: str = "",
    *,
    behaved=request_account(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    found = await collected_get_only_meta.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=collected_get_only_meta.Input(id=id),
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=found.to_dict())


async def get_search(
    q: str = "",
    *,
    behaved=request_shared(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify_shared.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    found = await collected_search.run(
        session=behaved.session,
        input=collected_search.Input(q=q),
    )
    return JSONResponse(status_code=200, content=found.to_dict())
