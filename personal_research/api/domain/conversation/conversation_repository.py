from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import JSON, DateTime, String, Uuid, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from personal_research.api.core.model import Model as CoreModel
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.common.exception import NotFoundError

from personal_research.api.domain.conversation.conversation import Conversation
from personal_research.api.domain.conversation.domain import Domain
from personal_research.api.domain.conversation.title import Title
from personal_research.api.domain.conversation.meta import Meta
from personal_research.api.domain.conversation.message.message import Message
from personal_research.api.domain.conversation.message.message_model import MessageModel
from personal_research.api.domain.conversation.message.message_model import to_message
from personal_research.api.domain.conversation.message.client_key import ClientKey
from personal_research.api.domain.conversation.message.status import Status

from personal_research.api.infrastructure.database.postgresql.repository import PostgresRepository


# #
# model

class ConversationModel(CoreModel):
    __tablename__ = "conversations"

    id: Mapped[UUID] = mapped_column(
        Uuid,
        primary_key=True,
    )
    account_id: Mapped[UUID] = mapped_column(
        Uuid,
        nullable=False,
        index=True,
        info={"scope": "account"},
    )
    domain: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )
    space_id: Mapped[UUID | None] = mapped_column(
        Uuid,
        nullable=True,
        index=True,
    )
    collected_id: Mapped[UUID | None] = mapped_column(
        Uuid,
        nullable=True,
        info={"ref": "collected"},
    )
    title: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )
    meta: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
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

def _to_conversation(model: ConversationModel) -> Conversation:
    conversation = Conversation(
        id=model.id,
        account_id=model.account_id,
        domain=Domain.from_str(model.domain),
        space_id=model.space_id,
        collected_id=model.collected_id,
        title=Title.from_str(model.title),
        meta=Meta.from_dict(model.meta),
        created_at=model.created_at,
        updated_at=model.updated_at,
        deleted_at=model.deleted_at,
        by_factory=True,
    )
    return conversation


# #
# repository

class ConversationRepository(PostgresRepository[Conversation, ConversationModel]):
    model = ConversationModel
    mapper = _to_conversation

    # #
    # read

    @classmethod
    @typecheck
    async def get_by_id(cls, *, session: AsyncSession, id: UUID, account_id: UUID, domain: Domain) -> Conversation:
        conversation = await cls._find(
            session=session,
            where=[
                ConversationModel.id == id,
                ConversationModel.account_id == account_id,
                ConversationModel.domain == domain.to_str(),
            ],
        )
        if conversation is None:
            raise NotFoundError("Conversation", str(id))
        return conversation

    @classmethod
    @typecheck
    async def search(cls, *, session: AsyncSession, account_id: UUID, domain: Domain, space_id: UUID | None = None) -> list[Conversation]:
        where = [
            ConversationModel.account_id == account_id,
            ConversationModel.domain == domain.to_str(),
        ]
        if space_id is not None:
            where.append(ConversationModel.space_id == space_id)
        return await cls._filter(session=session, where=where, order_by="updated_at", descending=True)

    @classmethod
    @typecheck
    async def search_by_collected_ids(cls, *, session: AsyncSession, account_id: UUID, collected_ids: list[UUID]) -> list[Conversation]:
        if not collected_ids:
            return []
        return await cls._filter(
            session=session,
            where=[
                ConversationModel.account_id == account_id,
                ConversationModel.domain == "space",
                ConversationModel.collected_id.in_(collected_ids),
            ],
            order_by="updated_at",
            descending=True,
        )

    @classmethod
    @typecheck
    async def search_deleted(cls, *, session: AsyncSession, account_id: UUID, domain: Domain) -> list[Conversation]:
        return await cls._filter(
            session=session,
            where=[
                ConversationModel.account_id == account_id,
                ConversationModel.domain == domain.to_str(),
            ],
            order_by="deleted_at",
            descending=True,
            deleted=True,
        )

    @classmethod
    @typecheck
    async def get_deleted_by_id(cls, *, session: AsyncSession, id: UUID, account_id: UUID, domain: Domain) -> Conversation:
        conversation = await cls._find(
            session=session,
            where=[
                ConversationModel.id == id,
                ConversationModel.account_id == account_id,
                ConversationModel.domain == domain.to_str(),
            ],
            deleted=True,
        )
        if conversation is None:
            raise NotFoundError("Conversation", str(id))
        return conversation

    @classmethod
    @typecheck
    async def count_deleted_with_space(cls, *, session: AsyncSession, space_id: UUID, deleted_at: datetime) -> int:
        return await cls._count(
            session=session,
            where=[
                ConversationModel.space_id == space_id,
                ConversationModel.deleted_at == deleted_at,
            ],
            deleted=True,
        )

    # #
    # create

    @classmethod
    @typecheck
    async def add_unless_exists(cls, *, session: AsyncSession, entity: Conversation) -> Conversation | None:
        models = await cls._rows_insert(
            session=session,
            model=ConversationModel,
            payloads=[entity.to_model()],
            ignore_conflict=True,
        )
        return _to_conversation(models[0]) if models else None

    # #
    # update

    @classmethod
    @typecheck
    async def update(cls, *, session: AsyncSession, entity: Conversation) -> Conversation:
        conversation = await cls._update(session=session, entity=entity)
        if conversation is None:
            raise NotFoundError("Conversation", str(entity.id))
        return conversation

    # #
    # delete

    @classmethod
    @typecheck
    async def remove_by_id(cls, *, session: AsyncSession, id: UUID, account_id: UUID, domain: Domain) -> Conversation:
        conversation = await cls._remove(
            session=session,
            id=id,
            where=[
                ConversationModel.account_id == account_id,
                ConversationModel.domain == domain.to_str(),
            ],
        )
        if conversation is None:
            raise NotFoundError("Conversation", str(id))
        return conversation

    @classmethod
    @typecheck
    async def remove_by_space_id(cls, *, session: AsyncSession, space_id: UUID, deleted_at: datetime) -> None:
        await cls._rows_update(
            session=session,
            model=ConversationModel,
            where=[
                ConversationModel.space_id == space_id,
                ConversationModel.deleted_at.is_(None),
            ],
            values={"deleted_at": deleted_at},
        )

    # #
    # restore

    @classmethod
    @typecheck
    async def restore_by_id(cls, *, session: AsyncSession, id: UUID) -> Conversation:
        conversation = await cls._restore(session=session, id=id)
        if conversation is None:
            raise NotFoundError("Conversation", str(id))
        return conversation

    @classmethod
    @typecheck
    async def restore_by_space_id(cls, *, session: AsyncSession, space_id: UUID, deleted_at: datetime) -> None:
        await cls._rows_update(
            session=session,
            model=ConversationModel,
            where=[
                ConversationModel.space_id == space_id,
                ConversationModel.deleted_at == deleted_at,
            ],
            values={"deleted_at": None},
        )

    # #
    # message

    @classmethod
    @typecheck
    async def search_messages(cls, *, session: AsyncSession, conversation_id: UUID) -> list[Message]:
        models = await cls._rows_select(
            session=session,
            model=MessageModel,
            where=[MessageModel.conversation_id == conversation_id],
            order_by="sequence",
        )
        return [
            to_message(m) for m in models
        ]

    @classmethod
    @typecheck
    async def count_messages(cls, *, session: AsyncSession, conversation_id: UUID) -> int:
        return await cls._rows_count(
            session=session,
            model=MessageModel,
            where=[MessageModel.conversation_id == conversation_id],
        )

    @classmethod
    @typecheck
    async def find_message_by_client_key(cls, *, session: AsyncSession, conversation_id: UUID, client_key: ClientKey) -> Message | None:
        models = await cls._rows_select(
            session=session,
            model=MessageModel,
            where=[
                MessageModel.conversation_id == conversation_id,
                MessageModel.client_key == client_key.to_str(),
            ],
            limit=1,
        )
        return to_message(models[0]) if models else None

    @classmethod
    @typecheck
    async def get_message_by_id(cls, *, session: AsyncSession, id: UUID, conversation_id: UUID) -> Message:
        models = await cls._rows_select(
            session=session,
            model=MessageModel,
            where=[
                MessageModel.id == id,
                MessageModel.conversation_id == conversation_id,
            ],
            limit=1,
        )
        if not models:
            raise NotFoundError("Message", str(id))
        return to_message(models[0])

    @classmethod
    @typecheck
    async def find_message_by_id(cls, *, session: AsyncSession, id: UUID) -> Message | None:
        models = await cls._rows_select(
            session=session,
            model=MessageModel,
            where=[MessageModel.id == id],
            limit=1,
        )
        return to_message(models[0]) if models else None

    @classmethod
    @typecheck
    async def search_notes(cls, *, session: AsyncSession, space_id: UUID, account_id: UUID) -> list[Message]:
        models = await cls._rows_select(
            session=session,
            model=MessageModel,
            where=[
                MessageModel.role == "assistant",
                MessageModel.rich.is_not(None),
                MessageModel.conversation_id.in_(
                    select(ConversationModel.id).where(
                        ConversationModel.space_id == space_id,
                        ConversationModel.account_id == account_id,
                        ConversationModel.deleted_at.is_(None),
                    )
                ),
            ],
            order_by="sequence",
            descending=True,
            limit=12,
        )
        return [
            to_message(m) for m in reversed(models)
        ]

    @classmethod
    @typecheck
    async def search_messages_by_status(cls, *, session: AsyncSession, status: Status, updated_before: datetime) -> list[Message]:
        models = await cls._rows_select(
            session=session,
            model=MessageModel,
            where=[
                MessageModel.status == status.to_str(),
                MessageModel.updated_at < updated_before,
                MessageModel.conversation_id.in_(
                    select(ConversationModel.id).where(
                        ConversationModel.deleted_at.is_(None),
                    )
                ),
            ],
            order_by="sequence",
        )
        return [
            to_message(m) for m in models
        ]

    @classmethod
    @typecheck
    async def add_message(cls, *, session: AsyncSession, entity: Message) -> Message:
        [model] = await cls._rows_insert(
            session=session,
            model=MessageModel,
            payloads=[entity.to_model()],
        )
        await cls.touch_by_id(session=session, id=entity.conversation_id)
        return to_message(model)

    @classmethod
    @typecheck
    async def update_message(cls, *, session: AsyncSession, entity: Message, status_was: Status | None = None) -> Message | None:
        payload = entity.to_model()
        id = payload.pop("id")
        where = [
            MessageModel.id == id,
            MessageModel.deleted_at.is_(None),
        ]
        if status_was is not None:
            where.append(MessageModel.status == status_was.to_str())
        models = await cls._rows_update(
            session=session,
            model=MessageModel,
            where=where,
            values={**payload, "updated_at": func.now()},
        )
        return to_message(models[0]) if models else None

    @classmethod
    @typecheck
    async def touch_by_id(cls, *, session: AsyncSession, id: UUID) -> None:
        await cls._rows_update(
            session=session,
            model=ConversationModel,
            where=[ConversationModel.id == id],
            values={"updated_at": func.now()},
        )
