from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import JSON, BigInteger, DateTime, Identity, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from personal_research.api.core.model import Model as CoreModel

from personal_research.api.domain.conversation.message.message import Message
from personal_research.api.domain.conversation.message.role import Role
from personal_research.api.domain.conversation.message.kind import Kind
from personal_research.api.domain.conversation.message.content import Content
from personal_research.api.domain.conversation.message.context import Context
from personal_research.api.domain.conversation.message.rich import Rich
from personal_research.api.domain.conversation.message.sources import Sources
from personal_research.api.domain.conversation.message.client_key import ClientKey
from personal_research.api.domain.conversation.message.status import Status
from personal_research.api.domain.conversation.message.error import Error


# #
# model

class MessageModel(CoreModel):
    __tablename__ = "messages"

    id: Mapped[UUID] = mapped_column(
        Uuid,
        primary_key=True,
    )
    sequence: Mapped[int] = mapped_column(
        BigInteger,
        Identity(),
        nullable=False,
        unique=True,
    )
    conversation_id: Mapped[UUID] = mapped_column(
        Uuid,
        nullable=False,
        index=True,
    )
    account_id: Mapped[UUID] = mapped_column(
        Uuid,
        nullable=False,
        info={"scope": "account"},
    )
    role: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )
    kind: Mapped[str | None] = mapped_column(
        String,
        nullable=True,
    )
    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    context: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
    )
    rich: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
    )
    sources: Mapped[list | None] = mapped_column(
        JSON,
        nullable=True,
    )
    question_id: Mapped[UUID | None] = mapped_column(
        Uuid,
        nullable=True,
        info={"ref": "messages"},
    )
    client_key: Mapped[str | None] = mapped_column(
        String,
        nullable=True,
    )
    status: Mapped[str | None] = mapped_column(
        String,
        nullable=True,
        index=True,
    )
    error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )


# #
# mapper

def to_message(model: MessageModel) -> Message:
    message = Message(
        id=model.id,
        conversation_id=model.conversation_id,
        account_id=model.account_id,
        role=Role.from_str(model.role),
        kind=(
            Kind.from_str(model.kind) if model.kind else None
        ),
        content=Content.from_str(model.content),
        context=(
            Context.from_dict(model.context) if model.context is not None else None
        ),
        rich=(
            Rich.from_dict(model.rich) if model.rich is not None else None
        ),
        sources=(
            Sources.from_json(model.sources) if model.sources is not None else None
        ),
        question_id=model.question_id,
        client_key=(
            ClientKey.from_str(model.client_key) if model.client_key is not None else None
        ),
        status=(
            Status.from_str(model.status) if model.status else None
        ),
        error=(
            Error.from_str(model.error) if model.error is not None else None
        ),
        created_at=model.created_at,
        updated_at=model.updated_at,
        deleted_at=model.deleted_at,
        by_factory=True,
    )
    return message
