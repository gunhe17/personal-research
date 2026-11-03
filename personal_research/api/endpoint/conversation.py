from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import Body
from pydantic import BaseModel
from starlette.responses import JSONResponse

from personal_research.api.behavior import request_account

from personal_research.api.usecase import event_group_open
from personal_research.api.usecase import origin_verify
from personal_research.api.usecase import account_token_verify
from personal_research.api.usecase import event_notify

from personal_research.api.usecase import conversation_search
from personal_research.api.usecase import conversation_search_by_collected
from personal_research.api.usecase import conversation_get
from personal_research.api.usecase import conversation_create
from personal_research.api.usecase import conversation_update
from personal_research.api.usecase import conversation_delete
from personal_research.api.usecase import conversation_ask
from personal_research.api.usecase import conversation_retry
from personal_research.api.usecase import conversation_cancel


# #
# body

class CreateBody(BaseModel):
    space_id: UUID | None = None
    collected_id: Any = None
    title: Any = None
    question: Any = None
    client_id: Any = None


class MessageBody(BaseModel):
    message_id: UUID


# #
# query


async def get_search_by_collected(
    collected_id: str = "",
    *,
    behaved=request_account(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    found = await conversation_search_by_collected.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=conversation_search_by_collected.Input(collected_id=collected_id),
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=found.to_dict())


async def get_search(
    domain: str,
    space_id: UUID | None = None,
    *,
    behaved=request_account(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    found = await conversation_search.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=conversation_search.Input(domain=domain, space_id=space_id),
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=found.to_dict())


async def get_detail(
    domain: str,
    conversation_id: UUID,
    *,
    behaved=request_account(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    found = await conversation_get.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=conversation_get.Input(domain=domain, id=conversation_id),
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=found.to_dict())


# #
# command


async def post_create(
    domain: str,
    body: CreateBody,
    *,
    behaved=request_account(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    created = await conversation_create.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=conversation_create.Input(
            domain=domain,
            space_id=body.space_id,
            collected_id=body.collected_id,
            title=body.title,
            question=body.question,
            client_id=body.client_id,
        ),
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=created.to_dict())


async def put_update(
    domain: str,
    conversation_id: UUID,
    body: dict[str, Any] = Body(default={}),
    *,
    behaved=request_account(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    updated = await conversation_update.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=conversation_update.Input(
            domain=domain,
            id=conversation_id,
            title=body.get("title"),
            collected_id=body.get("collected_id"),
        ),
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=updated.to_dict())


async def delete_conversation(
    domain: str,
    conversation_id: UUID,
    *,
    behaved=request_account(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    deleted = await conversation_delete.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=conversation_delete.Input(domain=domain, id=conversation_id),
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=deleted.to_dict())


async def post_message(
    domain: str,
    conversation_id: UUID,
    body: dict[str, Any] = Body(default={}),
    *,
    behaved=request_account(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    asked = await conversation_ask.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=conversation_ask.Input(
            domain=domain,
            id=conversation_id,
            content=body.get("content"),
            kind=body.get("kind"),
            context=body.get("context"),
            client_id=body.get("client_id"),
        ),
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=asked.to_dict())


async def post_retry(
    domain: str,
    conversation_id: UUID,
    body: MessageBody,
    *,
    behaved=request_account(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    retried = await conversation_retry.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=conversation_retry.Input(
            domain=domain,
            id=conversation_id,
            message_id=body.message_id,
        ),
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=retried.to_dict())


async def post_cancel(
    domain: str,
    conversation_id: UUID,
    body: MessageBody,
    *,
    behaved=request_account(
        event_group_open=event_group_open.run,
        origin_verify=origin_verify.run,
        account_token_verify=account_token_verify.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    cancelled = await conversation_cancel.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=conversation_cancel.Input(
            domain=domain,
            id=conversation_id,
            message_id=body.message_id,
        ),
        account_id=behaved.account_id,
    )
    return JSONResponse(status_code=200, content=cancelled.to_dict())
