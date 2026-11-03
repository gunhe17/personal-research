---
paths:
  - "personal_research/api/endpoint/internal/*.py"
---

# internal endpoint 패턴

내부 이벤트(NOTIFY)로 트리거되는 핸들러 — HTTP endpoint([endpoint.md](endpoint.md))의 worker 짝. 비즈니스 로직 0, payload→business 바인딩만. `endpoint/internal/{channel}.py`에 산다.

루트: [api/CLAUDE.md](../../../personal_research/api/CLAUDE.md) · external: [endpoint.md](endpoint.md) · UoW: [behavior.md](behavior.md) · 등록: [worker.md](worker.md)

---

## external vs internal — endpoint = "라우터가 디스패치하는 진입점"

endpoint는 트리거 무관, 라우터가 디스패치하는 진입점이다. external(HTTP)이 기본(`endpoint/` 루트), 내부 이벤트로 트리거되는 건 `internal/`로 가른다.

| | external (`endpoint/`) | internal (`endpoint/internal/`) |
|---|---|---|
| 트리거 | HTTP 요청 (외부 주소, pull) | NOTIFY 이벤트 (내부, push) |
| router | `Router(path, endpoint)` | `Work(channel, handler)` |
| 응답 | `JSONResponse` | 없음 (fire-and-forget) |
| 등록 | `bin/server.py` | `bin/worker.py` |

→ "internal endpoint"는 모순이 아니라 외부 주소가 아닌 **내부 이벤트로 트리거되는 진입점**(webhook 핸들러 결).

## 책임 — business 바인딩만 (얇게)

payload 파싱 + business(usecase)를 worker 봉투에 바인딩. claim·실패 기록 단계는 봉투가(칸 `event_claim`·`event_fail`), 실행·성공 확정은 business(`event_dispatch`)가 소유 — internal endpoint는 둘을 잇기만 한다.

```python
# good: payload 파싱 + worker UoW(reaction·reaction_team) 안에서 business 호출
async def on_event_group(raw: str) -> None:
    payload = json.loads(raw)
    if payload.get("team_id"):
        await _drain_team(
            team_id=UUID(payload["team_id"]),
            event_group_id=UUID(payload["id"]),
        )
    else:
        await _drain(
            event_group_id=UUID(payload["id"]),
        )


async def on_sweep() -> None:
    # tenants
    async with sweep() as behaved:
        team_ids = await event_search_tenant.run(session=behaved.session)

    # team
    for team_id in team_ids:
        async with sweep_team(team_id=team_id) as behaved:
            pending = await event_search.run(session=behaved.session)
        if pending:
            await _drain_team(team_id=team_id)

    # teamless
    async with sweep() as behaved:
        pending = await event_search.run(session=behaved.session)
    if pending:
        await _drain()


async def _drain_team(*, team_id: UUID, event_group_id: UUID | None = None) -> None:
    while True:
        async with reaction_team(
            team_id=team_id,
            event_group_id=event_group_id,
            event_claim=event_claim.run,
            event_fail=event_fail.run,
        ) as behaved:
            if behaved is None:
                return
            await event_dispatch.run(session=behaved.session, reaction=behaved.reaction, event_group=behaved.event_group)
```

- 핸들러 네이밍 `on_{channel}` — 트리거(채널)를 접두(HTTP `post_create`가 메서드를 접두하듯, 출처를 이름에서)
- NOTIFY 핸들러 인자는 raw payload(`str`) — `json.loads`로 풀어 `id`·`team_id`를 꺼내 UoW에 넘긴다. UoW는 그 `team_id`를 tenant로 걸고 그 event group의 reaction만 claim한다. `team_id`는 권한이 아니라 힌트 — 위조돼도 RLS가 그 팀 행만 보여준다. 행위자는 claim한 reaction의 `event_groups` 행이 권위(UoW가 읽음)
- 스위퍼 핸들러 `on_sweep()`은 인자 없음 — `teams`(RLS 아님)에서 팀 id를 읽어 팀마다 tenant를 걸고 재처리 대상이 있으면 NOTIFY와 같은 경로(`_drain_team`·`_drain`)로 비운다. 마지막에 tenant 없이 한 번(team 없는 event group)
- 봉투(claim→business, 예외 시 롤백 후 fail 기록)는 `behavior/worker/`의 `reaction`(team 없음)·`reaction_team`이 소유하고 — payload `team_id` 유무로 endpoint가 고른다 —, claim·fail 단계는 칸(`event_claim`·`event_fail`)에 usecase를 넘긴다. 성공 확정은 business(`event_dispatch.run`), 재시도 판정은 봉투 Rollback([retry.md](retry.md)). 실패는 봉투가 기록 후 삼키므로 `_drain` 루프는 다음 reaction으로 계속된다. `behaved is None`(claim 실패 = 다른 worker 선점)이면 종료
- 등록은 `bin/worker.py`의 `Work`(합성 루트) — 핸들러는 정의만 ([worker.md](worker.md))

## 안티패턴

- internal endpoint가 claim/fail usecase를 직접 호출하거나 예외를 잡아 실패 기록 → `behavior/worker/` 봉투가 ([behavior.md](behavior.md))
- tenant 없이 여러 팀 reaction을 한꺼번에 claim → NOTIFY는 payload 팀, 스위퍼는 팀마다
- 라우팅·reaction 등 비즈니스 로직 작성 → usecase(`event_dispatch`)로
- `JSONResponse`/응답 반환 → internal은 fire-and-forget
- 핸들러가 자기를 라우터에 등록 → `bin/worker.py` 단일 출처 ([worker.md](worker.md))
