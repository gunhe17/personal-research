from __future__ import annotations

from dataclasses import dataclass

from personal_research.api.core.event import Event as CoreEvent
from personal_research.api.core.validate import typecheck
from personal_research.api.core.value_object import Act as CoreAct

from personal_research.api.domain.conversation.conversation import Conversation
from personal_research.api.domain.conversation.message.message import Message


@dataclass(frozen=True, kw_only=True)
class ConversationEvent(CoreEvent[Conversation]):

    # #
    # factory

    @classmethod
    @typecheck
    def created(cls, *, conversation: Conversation) -> tuple["ConversationEvent", Conversation]:
        return cls(act=CoreAct.created(), entity=conversation, payload=cls._payload(conversation), by_factory=True), conversation

    @classmethod
    @typecheck
    def read(cls, *, conversation: Conversation) -> tuple["ConversationEvent", Conversation]:
        return cls(act=CoreAct.read(), entity=conversation, payload=cls._payload(conversation), by_factory=True), conversation

    @classmethod
    @typecheck
    def updated(cls, *, conversation: Conversation) -> tuple["ConversationEvent", Conversation]:
        return cls(act=CoreAct.updated(), entity=conversation, payload=cls._payload(conversation), by_factory=True), conversation

    @classmethod
    @typecheck
    def deleted(cls, *, conversation: Conversation) -> tuple["ConversationEvent", Conversation]:
        return cls(act=CoreAct.deleted(), entity=conversation, payload=cls._payload(conversation), by_factory=True), conversation

    # #
    # payload

    @staticmethod
    def _payload(conversation: Conversation) -> dict:
        return {"id": str(conversation.id), "domain": conversation.domain.to_str()}


@dataclass(frozen=True, kw_only=True)
class MessageEvent(CoreEvent[Message]):

    # #
    # factory

    @classmethod
    @typecheck
    def created(cls, *, message: Message) -> tuple["MessageEvent", Message]:
        return cls(act=CoreAct.created(), entity=message, payload=cls._payload(message), by_factory=True), message

    @classmethod
    @typecheck
    def updated(cls, *, message: Message) -> tuple["MessageEvent", Message]:
        return cls(act=CoreAct.updated(), entity=message, payload=cls._payload(message), by_factory=True), message

    # #
    # payload

    @staticmethod
    def _payload(message: Message) -> dict:
        return {
            "id": str(message.id),
            "conversation_id": str(message.conversation_id),
            "role": message.role.to_str(),
            "status": (
                message.status.to_str() if message.status else None
            ),
        }
