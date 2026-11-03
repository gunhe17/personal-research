---
paths:
  - "personal_research/api/core/exception.py"
  - "personal_research/api/infrastructure/**/exception.py"
  - "personal_research/api/behavior/worker/reaction*.py"
  - "personal_research/api/domain/event/reaction/reaction.py"
  - "personal_research/api/usecase/event_dispatch.py"
  - "personal_research/api/usecase/event_fail.py"
---

# retry

재시도의 단위는 **트랜잭션**이다. 트랜잭션 안에서는 다시 시도하지 않는다 — 실패하면 롤백하고, 큐(reaction)가 새 트랜잭션에서 처음부터 다시 실행한다. in-process 재시도 도구는 두지 않는다.

루트: [api/CLAUDE.md](../../../personal_research/api/CLAUDE.md) · 예외: [exception.md](exception.md) · 큐: [domain-event.md](domain-event.md) · 봉투: [behavior.md](behavior.md)

---

## 이 문서

| 섹션 | 핵심 규칙 |
|------|----------|
| 역할 분담 | 분류 = 예외 `retryable` · 판정 = worker 봉투 Rollback · 규칙 = `Reaction.fail` · 숫자 = `ReactionConfig` |
| retryable | 클래스 기본값 + raise 자리 덮어쓰기. 없으면 재시도 안 함 |
| 판정 한 곳 | 실행 중 나온 모든 예외는 봉투 Rollback 구역이 받아 기록하고 삼킨다 |
| 제약 | 트랜잭션 안 재시도 없음 · reaction은 실행만 · 외부 부작용은 at-least-once |

---

## 역할 분담

```
예외 (분류)        ApplicationError.retryable = False          종류의 기본값
                   NotificationTransientError.retryable = True
                   raise X(..., retryable=True)                그 건만 덮어쓰기
behavior 봉투      실행 트랜잭션 롤백 → Rollback 구역에서 event_fail(error, retryable) → 삼킴
usecase            event_dispatch는 실행만 (try/except·savepoint 없음), event_fail은 기록만
domain Reaction    retryable이면 attempts+1·백오프·상한 / 아니면 즉시 failed
config             MAX_ATTEMPTS · BACKOFF_BASE_SEC · BACKOFF_CAP_SEC
worker/ 어댑터      루프만 — 재시도를 모른다
```

- 백오프 식은 `Reaction.fail` 한 곳에만 있다
- 큐 밖에서 다시 시도하는 경로(usecase·어댑터 안 루프)를 만들지 않는다 — 시도 횟수가 곱해지고 기록에 안 남는다

## retryable — 예외가 재시도 가능성을 선언

- base `ApplicationError.retryable = False`. 재시도해도 되는 종류만 서브클래스에서 `True`로 켠다
- 같은 종류를 raise 자리에서 갈라야 하면 생성자 `retryable=`로 그 인스턴스만 덮어쓴다. 구체 예외는 필요해질 때 인자를 뚫어 base로 넘긴다. 덮어쓰기는 어댑터 안에서만 — 분류가 흩어지지 않게
- 어느 raw 오류가 transient인지 판정은 어댑터 몫([exception.md](exception.md))
- 인스턴스 덮어쓰기를 허용해야 하므로 `ClassVar`가 아니다 — 예외는 dataclass가 아니라 VO hint 규칙([value-object.md](value-object.md) "hint")과 무관
- 속성이 없는 raw 예외는 재시도하지 않는다 — 어댑터가 typed로 바꿨어야 하는 버그로 본다([INV-4])

```python
# good: 종류로 — 어댑터가 종류를 고른다
class NotificationTransientError(NotificationError):
    retryable: bool = True

except (SMTPServerDisconnected, OSError): raise NotificationTransientError(reason=...)  # 재시도
except SMTPRecipientsRefused:             raise NotificationError(reason=...)           # 즉시 failed

# good: 같은 종류를 그 건만
raise CoreDevelopError(message=..., code=500, retryable=True)

# bad: 판정을 호출부마다 isinstance 로
if isinstance(error, (TimeoutError, NotificationTransientError)): ...
```

## 판정 한 곳 — worker 봉투 Rollback

- 실행 트랜잭션에서 나온 예외(reaction 안이든 dispatch 안이든 커밋 중이든)는 전부 봉투가 받는다. 롤백 후 Rollback 구역의 새 트랜잭션에서 `event_fail(error=..., retryable=getattr(error, "retryable", False))`
- 기록 후 예외를 삼킨다 — 실패 한 건이 drain을 멈추지 않고 다음 reaction으로 넘어간다. 실패는 reaction 행(`status`·`attempts`·`error`)에 남고, 최종 failed는 stderr 한 줄
- 실패한 시도의 DB 변경은 트랜잭션 롤백으로 사라진다 — reaction 안에서 savepoint를 쓰지 않는다

```
시도 1:  [tx] claim  →  [tx] reaction 실행 → 예외 → 롤백  →  [tx] event_fail 기록 → 삼킴
              … next_attempt_at 이후 …
시도 2:  [tx] claim  →  [tx] reaction 실행 → 성공 → commit
```

## 제약

- 트랜잭션 안 재시도 없음 — DB 오류는 session을 오염(`PendingRollbackError`)시켜 같은 트랜잭션에서 다시 시도할 수 없고, 외부 호출을 기다리면 DB 연결과 lease를 쥔 채 잠든다
- 재실행 안전(멱등) — 재시도는 reaction 전체를 다시 돈다. 되돌릴 수 없는 외부 동작 1개 = reaction 1개([domain-event.md](domain-event.md))
- 일시적 오류도 최소 `BACKOFF_BASE_SEC`를 기다린다 — 즉시 재시도가 필요한 경로가 생기면 그때 정한다
- DB 동시성 충돌(데드락·직렬화 실패) 재시도가 필요해지면 주체는 트랜잭션을 여는 봉투다 — 지금은 경로가 없어 만들지 않는다

## 안티패턴

- usecase·어댑터 안에서 sleep 후 다시 호출 → 큐가 새 트랜잭션에서 재실행
- `event_dispatch`가 예외를 잡아 직접 실패 기록 → 봉투 Rollback 한 곳
- 마커 믹스인(`class X(Base, RetryError)`)으로 재시도 가능 표시 → `retryable` 속성
- raw 예외를 재시도 대상으로 기본 취급 → 기본 `False`, 어댑터가 typed로 분류
- 백오프 식을 여러 곳에 → `Reaction.fail` 하나
