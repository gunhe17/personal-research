---
paths:
  - ".claude/hooks/**"
  - ".claude/rules/**"
  - "personal_research/api/.claude/**"
  - "personal_research/api/bin/develop.py"
---

# 규칙 검사

규칙은 문서에 쓰고, 지켜야 하는 것은 hook으로 강제한다. 소스만 보고 판단할 수 있는 규칙은 전부 hook 대상이다. 이 문서가 "어느 규칙을 무엇이 강제하나"의 단일 출처.

## 실행 시점

검사는 hook 스크립트에서 한 번 정의하고 두 시점에 돈다.

| 시점 | 범위 | 실패 시 |
|---|---|---|
| 편집 (Claude PostToolUse hook) | 편집한 파일과 관련된 검사 | 위반을 Claude에 전달 |
| dev 서버·워커 시작 (`is_develop()`만) | 저장소 전체 — `check_all.py`가 각 hook의 `run_all()`을 모음 | 위반 목록 출력 후 시작 중단 |

- 시작을 막는 건 에러만. 경고(column-scope 축 이름 등)는 막지 않는다
- 운영은 검사하지 않는다. 운영 코드는 `.claude/`를 import하지 않고 `bin/develop.py`가 파일 경로로 불러온다
- 수동 실행: `python .claude/hooks/check_all.py`

## 강제 지도

| 규칙 (문서) | 검사 |
|---|---|
| 계층 import 방향 (global.md [INV-1]) | `check_code_rules.layering` |
| domain은 방언 import 금지 (repository.md) | `check_code_rules.dialect_free` |
| 자식 엔티티 폴더에 repo 금지 (repository.md) | `check_code_rules.aggregate_folder` |
| repo 인스턴스화 금지 (repository.md [INV-6]) | `check_code_rules.repository_instance` |
| reaction 등록부 정합 (domain-event.md) | `check_code_rules.event_reactions` |
| 예외 key·params ↔ i18n 템플릿 (exception.md) | `check_code_rules.i18n_catalog` |
| core import는 `Core*` 별칭 (conventions.md) | `check_code_rules.core_alias` |
| 주석 형식 (conventions.md) | `check_label_comments` |
| usecase 공개 함수는 `@typecheck run` 하나 (usecase-flow.md) | `check_code_rules.usecase_shape` |
| endpoint가 부르는 usecase는 `Output` 반환 (usecase-flow.md [INV-8]) | `check_code_rules.usecase_output` |
| VO hint는 `ClassVar` (value-object.md) | `check_code_rules.value_object_hint` |
| 신원 값은 `behaved`에서만 (endpoint.md·behavior.md) | `check_code_rules.endpoint_behaved` |
| 칸 순서 = 시그니처, 칸 값 = `<칸>.run` (behavior.md) | `check_code_rules.envelope_slots` |
| 봉투 단계는 `_` 숨김 함수 (behavior.md) | `check_code_rules.behavior_steps` |
| 핸들러 접두 `get_`·`post_`… / `on_` (endpoint.md·endpoint-internal.md) | `check_code_rules.endpoint_names` |
| 컬럼 scope·FK 이름·격리 완전성 (column-scope.md) | `check_column_scope` |

실행해야 아는 값은 hook이 아니라 코드 가드가 막는다 — `by_factory`(VO·Entity·Event, [INV-2]), `@typecheck`, `Memory.get`, RLS.

## 추적 중인 예외

`check_code_rules.py`의 `LAYER_TRACKED` — 알려진 [INV-1] 위반을 이름 붙여 허용한다. 새 위반은 그대로 잡힌다. 해소되면 목록에서 지운다.

| 파일 | 작업 표 |
|---|---|
| `infrastructure/database/postgresql/client.py` → domain | I2 |

문서화된 완화(`LAYER_RELAXED`)는 예외가 아니라 규칙이다 — domain repo의 `PostgresRepository` 상속과 `UniqueViolationError` 변환(repository.md).

## hook 대상이 아닌 규칙

판단 기준이 미묘해 오탐이 많은 서식 규칙은 문서로만 둔다 — 호출 인자 펼침, import 그룹 순서, 반환값 이름, usecase 본문 라벨(conventions.md·usecase-flow.md). 리뷰로 지킨다.

## 새 규칙 추가

1. 규칙 문서에 쓴다
2. 소스로 판단 가능하면 hook 스크립트에 검사 함수 + `CHECKS`에 관련 경로 등록 (`run_all()`이 자동으로 포함)
3. 일부러 어긴 코드를 scratch에 두고 검사 함수가 잡는지 확인 — 저장소에는 위반 파일을 만들지 않는다
4. 저장소 전체가 통과하는지 `check_all.py`로 확인 — 기존 위반은 고치거나 `LAYER_TRACKED`처럼 이름 붙여 추적
5. 위 "강제 지도"에 한 줄

## 안티패턴

- 소스로 판단 가능한 규칙을 문서로만 → hook 검사 함수로
- 코드 모양을 런타임 데코레이터(`@ordered` 등)로 검사 → hook
- 외부 서비스(MCP 등)에 기대는 검사 → 실패하면 조용히 통과해 검사가 없는 것과 같다. hook 안에서 직접
- 기존 위반 때문에 검사를 끔 → 고치거나 추적 예외로 이름 붙인다
