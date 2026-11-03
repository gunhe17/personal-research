---
name: collect
description: 사용자가 준 URL 이나 식별자를 수집하고 한국어 번역본까지 만든다. 화면의 collect 와 같은 worker 작업을 만들어 원문, 이미지, 번역을 처리한다. Use when the user gives an arXiv id, a paper/blog/X/GitHub/YouTube URL, or a collected document path and says "수집", "받아줘", "번역", "번역까지", "collect", "/collect".
---

# 수집과 번역

입력 하나를 화면의 collect 와 같은 작업으로 넘긴다. worker 가 원문을 받고, 이미지를 base64 텍스트로 저장하고, 계정의 Anthropic 인증으로 번역한다. 이 스킬은 번역하지 않고 문서 본문을 컨텍스트로 읽어 들이지 않는다.

명령은 프로젝트 루트에서 develop 스택(api, worker, agent)이 떠 있는 상태로 docker 안에서 실행한다.

```sh
dc() { docker compose --env-file .env/.env.develop -f .docker/docker-compose.develop.yml "$@"; }
dc exec -T api python -m personal_research.api.bin.collect job <입력> --email <계정 이메일>
```

- `--email` 은 작업을 소유하고 번역 인증을 쓸 계정이다. 모르면 `dc exec -T api python -m personal_research.api.bin.user list` 로 보고 사용자에게 묻는다.
- 명령은 작업이 끝날 때까지 기다린다. 단계 문장을 표준 오류에, 문서 `id` 를 표준 출력에 쓴다. 실패하면 1 로 끝난다.
- 입력 유형은 `collect.py detect <입력>` 과 같은 규칙으로 가린다. sync 가 관리하는 사이트는 받지 않는다(`sync.sh` 의 몫).
- 결과는 화면의 홈 대화에도 수집 카드로 남는다.

## 검사

```sh
dc exec -T api python -m personal_research.api.bin.collect check
```

## 보고

단계 문장, 문서 `id` 와 경로(`collect.py list`), 검사 결과를 적는다. 번역 단계가 인증 없음으로 실패했으면 그 계정의 설정 → Models → Anthropic 로그인이 필요하다고 알린다. `web` 이 `document/` 아래에 새 공급자를 만들었으면 `collected-rule.md` 의 공급자 표에 줄을 더해야 한다고 알린다.
