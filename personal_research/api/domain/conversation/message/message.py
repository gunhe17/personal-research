from __future__ import annotations

from dataclasses import dataclass, replace
from uuid import UUID

from personal_research.api.core.entity import Entity as CoreEntity
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.common.exception import ContextInvalidError
from personal_research.api.domain.common.exception import QuestionInvalidError

from personal_research.api.domain.conversation.message.role import Role
from personal_research.api.domain.conversation.message.kind import Kind
from personal_research.api.domain.conversation.message.content import Content
from personal_research.api.domain.conversation.message.context import Context
from personal_research.api.domain.conversation.message.rich import Rich
from personal_research.api.domain.conversation.message.sources import Sources
from personal_research.api.domain.conversation.message.client_key import ClientKey
from personal_research.api.domain.conversation.message.status import Status
from personal_research.api.domain.conversation.message.error import Error


@dataclass(frozen=True, kw_only=True)
class Message(CoreEntity):
    conversation_id: UUID
    account_id: UUID
    role: Role
    kind: Kind | None = None
    content: Content
    context: Context | None = None
    rich: Rich | None = None
    sources: Sources | None = None
    question_id: UUID | None = None
    client_key: ClientKey | None = None
    status: Status | None = None
    error: Error | None = None

    # #
    # factory

    @classmethod
    @typecheck
    def question(
        cls,
        *,
        conversation_id: UUID,
        account_id: UUID,
        kind: Kind,
        content: Content,
        context: Context,
        client_key: ClientKey,
        status: Status,
    ) -> "Message":
        # length
        text = content.to_str().strip()
        if not text or len(content.to_str()) > 10_000:
            raise QuestionInvalidError()

        # annotations
        annotations = context.to_dict().get("annotations") or []
        if not isinstance(annotations, list) or len(annotations) > 10:
            raise ContextInvalidError()

        message = cls(
            conversation_id=conversation_id,
            account_id=account_id,
            role=Role.user(),
            kind=kind,
            content=Content.from_str(text),
            context=context,
            client_key=client_key,
            status=status,
            by_factory=True,
        )
        return message

    @classmethod
    @typecheck
    def answer(cls, *, question: "Message", rich: Rich, sources: Sources) -> "Message":
        found = rich.to_dict()
        message = cls(
            conversation_id=question.conversation_id,
            account_id=question.account_id,
            role=Role.assistant(),
            content=Content.from_str(
                "\n\n".join(
                    [found["title"]] + [b["text"] for b in found["blocks"] if b.get("text")] + [found["follow_up"]]
                )
            ),
            rich=rich,
            sources=sources,
            question_id=question.id,
            by_factory=True,
        )
        return message

    @classmethod
    @typecheck
    def card(cls, *, question: "Message", content: Content, context: Context, sources: Sources | None) -> "Message":
        message = cls(
            conversation_id=question.conversation_id,
            account_id=question.account_id,
            role=Role.assistant(),
            kind=Kind.from_str("collect"),
            content=content,
            context=context,
            sources=sources,
            question_id=question.id,
            by_factory=True,
        )
        return message

    # #
    # evolve

    def with_status(self, status: Status, error: Error | None = None) -> "Message":
        return replace(
            self,
            status=status,
            error=error,
            by_factory=True,
        )

    # #
    # query

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "conversation_id": str(self.conversation_id),
            "role": self.role.to_str(),
            "kind": (
                self.kind.to_str() if self.kind else None
            ),
            "content": self.content.to_str(),
            "context": (
                self.context.to_dict() if self.context else None
            ),
            "rich": (
                self.rich.to_dict() if self.rich else None
            ),
            "sources": (
                self.sources.to_json() if self.sources else None
            ),
            "question_id": (
                str(self.question_id) if self.question_id else None
            ),
            "client_id": (
                self.client_key.to_str() if self.client_key else None
            ),
            "status": (
                self.status.to_str() if self.status else None
            ),
            "error": (
                self.error.to_str() if self.error else None
            ),
            "created_at": (
                self.created_at.isoformat() if self.created_at else ""
            ),
        }

    def to_model(self) -> dict:
        return {
            "id": self.id,
            "conversation_id": self.conversation_id,
            "account_id": self.account_id,
            "role": self.role.to_str(),
            "kind": (
                self.kind.to_str() if self.kind else None
            ),
            "content": self.content.to_str(),
            "context": (
                self.context.to_dict() if self.context else None
            ),
            "rich": (
                self.rich.to_dict() if self.rich else None
            ),
            "sources": (
                self.sources.to_json() if self.sources else None
            ),
            "question_id": self.question_id,
            "client_key": (
                self.client_key.to_str() if self.client_key else None
            ),
            "status": (
                self.status.to_str() if self.status else None
            ),
            "error": (
                self.error.to_str() if self.error else None
            ),
        }
