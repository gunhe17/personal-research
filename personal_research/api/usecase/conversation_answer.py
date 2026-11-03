from __future__ import annotations

import json

from personal_research.api.core.usecase import In as CoreIn
from personal_research.api.core.validate import typecheck

from personal_research.api.infrastructure.database.postgresql import notification


# #
# input

class Input(CoreIn):
    id: str


# #
# usecase

@typecheck
async def run(*, session, input: Input) -> None:
    # notify
    # 모델 실행은 reaction lease 보다 길어 트랜잭션 밖 answer 채널 worker 가 맡는다
    await notification.notify(
        session=session,
        channel=notification.ANSWER_CHANNEL,
        payload=json.dumps({"id": input.id}),
    )
