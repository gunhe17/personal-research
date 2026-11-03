---
paths:
  - "personal_research/api/behavior/*.py"
  - "personal_research/api/behavior/**/*.py"
---

# behavior

endpoint(내부 포함)의 usecase 전후 동작을 트랜잭션 구역 기준으로 정의하는 레이어. 봉투 하나 = 파일 하나. 각 단계의 로직은 usecase가, 언제·어느 session에서 실행할지는 봉투가 정한다.

> 온톨로지 · noun/verb: 봉투(명사, 절차의 틀)와 단계(동사, usecase)는 다른 범주 — 봉투는 순서·session·tenant만, 행위는 usecase가. → [ontology.md](../../../personal_research/api/.claude/documents/ontology.md)

---

## 정의

- 요청(또는 worker 작업) 하나 = 봉투 실행 하나 = `Memory` 하나. 단계는 봉투에 적힌 순서대로 돌고 값은 `Memory`로 주고받는다
- `Memory`는 `Memory.initialize(이름=값)`으로 만들면서 요청 입력을 넣고, 이후 `put(이름=값)`으로 쓰고 `get("이름")`으로 읽는다. `put` 전 `get`·선언 안 된 이름은 `DevelopError` — 단계 순서 실수가 `None`으로 흘러가지 않는다
- 구역 — server: `Pre-Commit`(커밋 전 — 트랜잭션 밖 단계 + usecase와 같은 session의 트랜잭션 블록, 블록을 나가며 커밋) → `Post-Commit`(커밋 후 응답 뒤, 새 session). 트랜잭션 경계는 `async with`가 보여주므로 따로 표시하지 않는다. worker: `Pre-Commit`(claim 트랜잭션 + 실행 트랜잭션) → `Rollback`(실행이 예외로 롤백된 뒤 실패 기록). 구역 이름은 메인 트랜잭션이 어떻게 끝났는가 기준 — `Pre-Commit`·`Post-Commit`·`Rollback` 셋뿐
- worker `Rollback`은 실행 중 나온 예외를 받는 유일한 곳 — 예외를 `Memory`에 넣고, 단계(`_fail_reaction`)가 `error`·`retryable`을 `event_fail`에 넘겨 기록한 뒤 삼킨다(drain은 다음 reaction으로). 재시도 판정 규칙은 [retry.md](retry.md)
- 결과 `Behaved`는 `yield`로 endpoint에 간다. endpoint가 usecase에 primitive로 풀어 넘긴다 — usecase는 `Behaved` 타입을 모른다(CLI 단독 실행 유지)

---

## 구조

```
behavior/
├── __init__.py              facade — 봉투만 노출
├── server/
│   ├── request.py           인증 없음 (public)
│   ├── request_account.py   + 세션 쿠키 인증 (user·trusted)
│   ├── request_admin.py     + 인증 + 관리자 인가 (admin)
│   └── request_shared.py    + 에이전트 bearer 또는 세션 쿠키 (shared)
└── worker/
    ├── reaction.py          이벤트 그룹: claim → 실행 → (예외 시) fail
    └── sweep.py             스위퍼 검색 session
```

---

## 봉투 — 라우트가 요구하는 절차 조합

| 봉투 | 칸 | `Behaved` |
|---|---|---|
| `request` | `event_group_open` · `origin_verify` · `event_notify` | `session` · `event_group_id` |
| `request_account` | + `account_token_verify` | + `account_id` · `account_token_id` |
| `request_admin` | + `account_token_verify` · `account_verify` | + `account_id` |
| `request_shared` | + `account_token_verify` (`_shared` 변형) | `session` · `event_group_id` |
| `reaction` | `event_claim` · `event_fail` | `session` · `reaction` · `event_group` |
| `sweep` | 없음 | `session` |

- `origin_verify`는 모든 server 봉투의 칸이다 — `Origin` 헤더가 있으면 그 host가 `X-Forwarded-Host`(없으면 `Host`)와 같아야 한다. 같은 출처 GET은 브라우저가 `Origin`을 보내지 않으므로 통과하고, 교차 출처 요청만 403이 된다
- 세션은 쿠키 `session`(봉투 flow의 `Cookie(alias="session")`), 에이전트는 `Authorization: Bearer <AGENT_TOKEN>`(`request_shared`만)

- 칸은 전부 필수, `Behaved` 필드도 전부 필수. 절차 조합이 다르면 봉투 파일을 새로 만든다 — optional 칸·`| None` 필드로 한 봉투에 섞지 않는다
- 이름은 `{다루는 단위}` + `_{확정하는 신원}` — server는 `request`, worker는 `reaction`·`sweep`이 단위, 신원은 `account`·`team`. 여럿이면 outer→inner
- team 유무로 절차(tenant)가 갈리면 봉투를 나눈다(`reaction`/`reaction_team`) — `team_id: UUID | None` 입력으로 한 봉투에 섞지 않는다. 어느 봉투를 쓸지는 입력이 도착하는 endpoint가 고른다
- 라우트-가변 입력(path `team_id`, `Authorization` header)은 봉투 flow의 시그니처로 받는다. 핸들러만 쓰는 path param은 봉투에 두지 않는다. 봉투가 받은 입력은 핸들러가 다시 받지 않고 `behaved`에서 꺼낸다([endpoint.md](endpoint.md), hook 강제)

---

## 칸 — usecase를 값으로 받는다

- 칸 이름 = 넣는 usecase 모듈명. 변형이 있는 칸은 공통 이름(`team_access_verify` ← `team_access_verify_member`·`_owner`)
- endpoint는 `module.run`을 호출하지 않고 넘긴다. 인자는 봉투가 `Memory`·session에서 채운다
- 라우트마다 고정인 선택은 어떤 변형 파일을 넘기느냐로 표현한다 — `partial`·`lambda` 쓰지 않음
- 모든 라우트에 같은 값이 들어가는 칸(`event_group_open`·`event_notify`)도 봉투 안에 숨기지 않고 칸으로 둔다 — endpoint에서 절차 전체가 보이는 게 우선. 그 단계가 없는 절차가 생기면 칸이 다른 봉투를 만든다
- 칸은 봉투 시그니처 순서대로 적고(적은 순서 = 실행 순서), 값은 `<칸 이름>.run` 또는 `<칸 이름>_<변형>.run`만 — `check_code_rules.py`의 `envelope_slots`가 강제
- 칸에 들어가는 usecase의 모양은 [usecase-flow.md](usecase-flow.md) "behavior 단위 usecase"

```python
# good: endpoint에서 절차가 순서대로 보인다
behaved=request_team(
    event_group_open=event_group_open.run,
    account_token_verify=account_token_verify.run,
    team_access_verify=team_access_verify_owner.run,
    event_notify=event_notify.run,
),

# bad: 칸 이름 ≠ 모듈명, 고정 선택을 partial로
request_team(authorize=partial(team_access_verify.run, role="owner"), ...)
```

---

## 트랜잭션과 tenant는 봉투가 소유

- 봉투가 session을 열고 tenant(`set_tenant`, 트랜잭션 로컬)를 건 뒤 칸 usecase에 `session=`으로 넘긴다. 칸 usecase는 session을 열거나 tenant를 걸지 않는다
- 커밋 전 트랜잭션과 `Post-Commit`은 다른 session, 같은 tenant — 커밋 후 새 트랜잭션이라 봉투가 tenant를 다시 건다
- 인가 다음에 tenant — 비멤버 `team_id`로 스코프를 걸기 전에 차단
- worker는 claim·실행·fail 트랜잭션마다 payload의 `team_id`를 tenant로 건다. 앱 연결은 RLS를 우회할 길이 없다([repository.md](repository.md) "테넌트 스코프")
- session은 `Memory`에 두지 않는다 — 구역 밖으로 새지 않게

```python
# good: 봉투 함수 안 — # flow 에서 순서(위), # step 에서 단계마다 읽고 쓰는 것(아래, 숨김 함수)
def request_team(*, event_group_open, account_token_verify, team_access_verify, event_notify) -> Behaved:

    # #
    # flow

    async def flow(background: BackgroundTasks, team_id: UUID, authorization: str | None = Header(default=None)) -> AsyncIterator[Behaved]:
        memory = Memory.initialize(authorization=authorization, team_id=team_id)

        # #
        # Pre-Commit

        await _open_event_group(memory)

        async with postgresql_transactional_session() as session:

            await _authenticate_account(memory, session=session)
            await _authorize_team(memory, session=session)
            await _scope_tenant(memory, session=session)

            yield Behaved(...)

        # #
        # Post-Commit

        background.add_task(_post_commit, memory)

    # #
    # step

    async def _authenticate_account(memory: Memory, *, session: AsyncSession) -> None:
        memory.put(
            account_id=await account_token_verify(
                session=session,
                authorization=memory.get("authorization"),
            )
        )

    async def _post_commit(memory: Memory) -> None:
        async with postgresql_transactional_session() as session:

            await _scope_tenant(memory, session=session)
            await _dispatch_events(memory, session=session)

    return Depends(flow, scope="function")
```

---

## 파일 모양

- 섹션 `# behaved`(`Behaved(CoreBehaved)`, frozen) → `# memory`(`Memory(CoreMemory)`, 쓸 이름을 필드로 선언 — 전부 `= None`) → `# {봉투}`(함수)
- 봉투 함수 안은 `# flow` → `# step`(호출자 위, 피호출자 아래). 단계는 `_` 숨김 함수로 칸 usecase를 클로저로 쓰고, `memory`에서 `get`해 usecase를 부른 뒤 결과를 `put`한다. 이름은 동사+목적어(`_open_event_group`·`_authenticate_account`·`_authorize_team`·`_scope_tenant`·`_dispatch_events`·`_claim_reaction`·`_fail_reaction`)
- `# flow`는 `await _{단계}(memory, session=session)` 한 줄씩 — 구역 안을 읽으면 동작 순서가 바로 보인다
- 단계의 결과는 중간 변수 없이 `memory.put(이름=await usecase(...))`로 바로 넣는다 — 단계 하나 = 문장 하나. 예외는 결과 하나를 여러 이름으로 나눠 넣을 때(튜플)뿐이고, 그때만 변수로 받는다

```python
# good
memory.put(
    account_id=await account_token_verify(
        session=session,
        authorization=memory.get("authorization"),
    )
)

# bad: 받아서 다시 넣는 중간 변수
account_id = await account_token_verify(session=session, authorization=memory.get("authorization"))
memory.put(account_id=account_id)
```
- 봉투 함수는 칸을 키워드 전용으로 받아 flow를 반환한다 — server는 `Depends(flow, scope="function")`(반환 타입은 `Behaved`라 endpoint의 `behaved`가 타입을 안다), worker는 `@asynccontextmanager` flow를 호출한 컨텍스트(`return flow()`)
- 응답 시점: COMMIT은 응답 전, `Post-Commit`은 응답 뒤. `scope="function"`이라 `yield` 아래(커밋)가 응답 전에 끝나 커밋 실패가 500으로 보인다. `Post-Commit`은 `BackgroundTasks`(`background.add_task(_post_commit, memory)`)로 응답 뒤에 돈다 — 크리티컬하지 않은 단계만 두고, 실패해도 응답은 바뀌지 않는다(놓친 notify는 스위퍼가 처리)
- 같은 단계가 봉투마다 반복돼도 봉투 파일 안에 둔다 — 파일 하나로 요청 전체가 읽히는 게 우선. 반복이 부담되면 그때 공유 단계로 꺼낸다
- facade는 봉투 함수만 노출. `Behaved`·`Memory`는 내부

---

## 안티패턴

- `scope` 기본값(`request`)으로 봉투를 쓰기 → 커밋이 응답 뒤라 커밋 실패가 200으로 숨는다. 봉투가 `Depends(flow, scope="function")`를 반환
- 봉투에 repo·infra 호출 로직 → usecase로 (`set_tenant`만 예외 — 트랜잭션 설정이지 행위가 아님)
- 칸 usecase가 session을 열거나 tenant를 건다 → 봉투가 열고 넘긴다
- optional 칸으로 봉투 하나를 여러 절차에 재사용 → 봉투 파일 분리
- session을 `Memory`에 → 구역 밖에서 닫힌 session을 쓰게 된다
- `memory.account_id`처럼 속성으로 직접 읽고 쓰기 → `put`/`get` (저장 전 읽기를 막지 못한다)
- `# flow`에서 usecase를 직접 부르고 `put` → 단계 함수로 감싸 `# flow`엔 단계 이름만
- endpoint가 `Behaved`를 usecase에 통째로 → primitive로 풀어 넘긴다
