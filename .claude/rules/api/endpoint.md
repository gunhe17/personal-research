---
paths:
  - "personal_research/api/endpoint/*.py"
---

# endpoint 패턴

FastAPI route handlers. usecase 호출 + HTTP 응답 변환. 비즈니스 로직 0. `endpoint/{aggregate}.py`에 산다.

루트: [api/CLAUDE.md](../../../personal_research/api/CLAUDE.md) · 흐름: [usecase-flow.md](usecase-flow.md) · 등록: [server.md](server.md)

---

## 이 문서

| 섹션 | 핵심 규칙 |
|------|----------|
| **책임** | usecase 호출 + HTTP 응답 변환만. 비즈니스 로직 0 |
| **핸들러 네이밍** | HTTP 메서드 접두 — `post_create` / `get_reveal` |
| **등록** | endpoint가 아니라 합성 루트 `bin/server.py`에서 ([server.md](server.md)) |

---

## 책임 + 패턴

aggregate별 route handler 모음(`secret.py`). usecase 함수를 호출하고 결과(`Output`)를 `.to_dict()`로 직렬화해 HTTP 응답으로 변환만 한다 — **[INV-8]**.

```python
from starlette.responses import JSONResponse

from personal_research.api.behavior import request

from personal_research.api.usecase import event_group_open
from personal_research.api.usecase import event_notify

from personal_research.api.usecase import auth_register

# #
# command

async def post_register(
    body: auth_register.Input,
    *,
    behaved=request(
        event_group_open=event_group_open.run,
        event_notify=event_notify.run,
    ),
) -> JSONResponse:
    registered = await auth_register.run(
        session=behaved.session,
        event_group_id=behaved.event_group_id,
        input=body,
    )
    return JSONResponse(status_code=200, content=registered.to_dict())
```

- 핸들러는 HTTP 메서드 접두 — `post_create`/`get_reveal`. 라우트 메서드를 이름에서 바로 읽는다(usecase는 모듈명 `secret_create`·`secret_reveal`로 구분)
- 의존성은 behavior 봉투 하나(`behaved=request_*(...)` — 봉투가 `Depends`를 반환) — 칸에 usecase를 넘겨 절차를 endpoint에서 보이게 한다([behavior.md](behavior.md)). `session`·`event_group_id`·`account_id`는 `Behaved`에서 꺼내 usecase에 primitive로 전달 ([INV-5])
- 봉투가 받는 입력과 신원(`session`·`event_group_id`·`account_id`·`team_id`)은 핸들러 시그니처에 두지 않고, usecase(`*.run(...)`)에는 `behaved.<같은 이름>`으로만 넘긴다 — 인가를 통과한 값 하나만 쓰게. 같은 이름의 다른 대상(삭제할 멤버 등)은 역할을 붙여 이름을 가른다(`member_account_id`). `check_code_rules.py` hook이 강제

```python
# good
async def get_reveal(secret_id: UUID, *, behaved=request_team(...)):
    await secret_reveal.run(..., team_id=behaved.team_id)

# bad: path 값을 그대로 — 인가한 값과 출처가 둘
async def get_reveal(team_id: UUID, secret_id: UUID, *, behaved=request_team(...)):
    await secret_reveal.run(..., team_id=team_id)
```
- 검증/도메인 조작/transaction 조정은 전부 아래 레이어가 — endpoint는 얇게
- 예외는 직접 처리하지 않는다 — `ClientError`/`DevelopError`가 핸들러로 자동 분기 ([INV-4], [exception.md](exception.md))
- 등록은 endpoint가 아니라 `bin/server.py`(합성 루트)에서 — endpoint는 핸들러만 정의([server.md](server.md))

---

## 안티패턴

- endpoint에서 입력 검증·도메인 조작·transaction 조정 → 아래 레이어로, endpoint는 얇게
- 예외를 endpoint에서 try/except → 핸들러 자동 분기 ([INV-4])
- usecase 결과를 재가공/래핑 → `Output.to_dict()` 그대로 응답 ([INV-8])
- endpoint가 자기를 라우터에 등록 → `bin/server.py` 단일 출처 ([server.md](server.md))
