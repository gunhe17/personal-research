# 온톨로지 — 규칙의 생성 문법

개별 규칙이 아니라 **규칙을 낳는 축**을 정의한다. "왜 이 이름꼴인가 / 왜 이 필드가 여기 사는가"의 판단 기준. rule 문서는 이 축을 특정 레이어에 적용한 사례 + `paths:` 트리거를 갖고, 근거(왜 온톨로지)는 여기가 SSOT.

`@`-import 전용(api CLAUDE.md에서 로드). 트리거 없음 — api 작업 내내 always-on.

INV 정의: [global.md](global.md) · 근거·세부: rule 문서(`../rules/api/*.md`)

---

## 왜 온톨로지로 보나

규칙 대부분은 파일 위치가 아니라 **존재의 종류**로 정해진다 — 무엇이 같은가(identity), 존재냐 행위냐(noun/verb), 본질이냐 맥락이냐(essence/accident). 종류가 앞서면 배선·네이밍·저장 위치가 따라 나온다. 종류를 흐리면(명사를 동사로, 본질을 우연으로) 조립이 어긋난다 — 안티패턴 대부분이 이 흐림이다.

---

## 축 (generative grammar)

| 축 | 질문 | 왜 온톨로지 | 발현 |
|----|------|-------------|------|
| identity | 무엇이 둘을 같게 하나 | 동일성 기준이 그 개체의 종류를 정의 — 저장·비교·재시도 전략이 여기서 갈림 | Value=구조[INV-2] · Entity=UUID · Event occurrence=event_id(멱등) |
| noun/verb | 존재냐 행위냐 | 환원 불가한 두 범주 — 섞으면 종류가 흐려지고 배선이 어긋남 | 봉투⊥usecase 단계 · VO/Entity⊥UseCase · 이벤트 주어-동사-목적어 |
| essence/accident | 본질로 아나, 맥락이 찍나 | 순수성의 근거 — 본질만 개체에, 우연은 경계가 스탬프 | Event 순수[INV-7] · 봉투 정직성 · context 주입 |
| type/instance | 보편이냐 개별이냐 | 한 개체에 두 정체성 공존, 출처가 다름 — 안 가르면 라우팅과 멱등이 섞임 | `EventGroup.name`(type, usecase 소유) vs `EventGroup.id`(instance, 요청당 생성) · VO hint(`_allowed_list` 등, type — `ClassVar`) vs `_value`(instance) |
| taxonomy | 어느 상위 범주인가 | 상위 범주가 하위의 처리를 결정 | 예외 Client/Develop[INV-4] · 레이어 의존[INV-1] |
| mereology | 무엇의 부분인가 | 부분-전체가 접근 경로·트랜잭션 경계를 정함 | aggregate⊃VO·child · EventGroup⊃Event · 1 usecase=1 tx[INV-5] |

각 축의 핵심:

- **identity** — "같음의 기준"이 종류다. 값은 내용이 같으면 같음 → frozen + `by_factory`(검증된 구성만 그 값이 됨). 개체는 id가 같으면 같음(내용 달라도) → raw UUID. 발생은 `event_id`로 같음 → at-least-once 멱등.
- **noun/verb** — 무엇이다(존재) vs 무엇을 한다(행위). 이벤트는 문장이라 셋 다 명시: `actor_account_id`(주어) `act`(동사) `act_entity`(목적어).
- **essence/accident** — 개체가 *본질적으로* 아는 것 vs *맥락이 나중에 찍는* 것. Event는 자기 aggregate+평문이 본질, actor·team·묶음id는 우연 → emit이 스탬프. 봉투가 "다 optional"이면 우연을 본질로 위장한 것(금지).
- **type/instance** — `name`은 usecase마다 고정(type, 그 usecase가 단일 출처) → 라우팅 키. `id`는 실행마다 새로(instance, 요청당 1개 스레딩) → 멱등 키.

---

## 온톨로지 공리 vs 엔지니어링 관례

INV이 다 온톨로지는 아니다. **종류·동일성·본질**을 말하면 공리(굽히면 종류 체계가 바뀜), **코드 위치·모양**을 말하면 관례(SSOT·일관성이 목적).

| INV | 성격 | 축 / 목적 |
|-----|------|-----------|
| INV-1 | 공리 | taxonomy — 의존 부분순서 + "어댑터는 도메인 무지"(essence) |
| INV-2 | 공리 | identity — Value 구조 동일성 게이트 |
| INV-4 | 공리 | taxonomy — 예외 책임 범주(클라 4xx / 서버 5xx) |
| INV-7 | 공리 | essence/accident — Event가 아는 것의 경계 |
| INV-10 | 공리 | identity — 도메인 값 = 검증된 종류, raw 아님 |
| INV-3 | 관례 | not-found 가드의 단일 발생처(repo) |
| INV-5 | 관례 | UoW 경계(mereology 성격이나 운영 규약) |
| INV-6 | 관례 | repo 호출 규약(stateless) |
| INV-8 | 관례 | 응답 shape 일관 |
| INV-9 | 관례 | unique 강제의 단일 발생처(repo) |

- 공리를 어길 땐 종류 체계가 바뀌는 것 → 설계 재검토(국소 판단 불가).
- 관례를 어길 땐 일관성·SSOT 손해 → 국소 판단 가능하나 사유를 남긴다.

---

## 실행 단계 판단 절차

새 요소·리뷰 시 파일 위치를 묻기 전에:

1. **identity** — 무엇이 둘을 같게 하나? → 값이면 Value(frozen+factory), 참조면 Entity(UUID), 발생이면 `event_id`.
2. **noun/verb** — 존재냐 행위냐? 섞였으면 가른다(명사=봉투/VO, 동사=usecase).
3. **essence/accident** — 개체가 본질로 아는 것만 담았나? 맥락값(actor·team·묶음)은 경계(emit·behavior)가 스탬프.
4. **INV은 공리로** — 준수 검사 = 모델 체킹. `show_layering`이 INV-1 공리의 체커.
