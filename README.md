# Personal Research

AI 모델과 에이전트에 관한 외부 문서를 원문 그대로 모으고 한국어 번역본을 나란히 두는 저장소다. 화면(`wui`), 서버(`api`), 작업자(`worker`), 모델 실행기(`agent`), DB(`database`, PostgreSQL) 를 Docker 로 띄운다. 수집한 문서의 이미지도 base64 텍스트로 DB 에 함께 둔다.

## 준비

- Docker Desktop
- 아래 중 하나 이상의 요금제 계정: ChatGPT(Codex), Claude, SuperGrok

## 설치

```sh
sh script/env-generate.sh develop
```

`.env/.env.develop.example` 을 `.env/.env.develop` 으로 복사하고, DB 비밀번호와 agent 토큰과 암호화 키(`DEVELOP_ENCRYPTION_KEY`)를 무작위 값으로 채운다. 파일이 이미 있으면 비어 있는 자리만 채우고 덮어쓰지 않는다. 저장한 로그인 정보와 API 키를 암호화 키로 암호화하므로 이 파일을 잃지 않게 둔다.

처음 한 번 관리자 계정을 만든다. 비밀번호를 두 번 묻는다.

```sh
sh script/develop/docker-compose-up.sh
docker compose --env-file .env/.env.develop -f .docker/docker-compose.develop.yml exec api python -m personal_research.api.bin.user add <이메일> --name <이름>
```

함께 쓸 사람은 관리자가 화면에서 추가한다. 톱니바퀴 → Account → Users 에서 이름과 이메일을 넣으면 무작위 비밀번호가 한 번만 나오므로 복사해 전한다. 받은 사람은 Account → Profile 에서 자기 비밀번호로 바꾼다. 수집한 문서는 모두가 함께 보고, 대화와 모델 로그인·API 키는 사람마다 따로다. 각자 자기 계정에 저장한 요금제나 API 키로만 답변과 번역을 받는다. 관리자 비밀번호를 잊으면 `user.py reset <이메일>` 으로 바꾼다.

## 실행

```sh
sh script/develop/docker-compose-up.sh
```

브라우저에서 http://localhost:3000 을 연다. 포트는 `.env/.env.develop` 의 `DEVELOP_WUI_PORT` 다.

같은 네트워크의 다른 기기(폰, 태블릿)에서는 이 컴퓨터의 주소로 연다. 주소는 macOS 에서 `ipconfig getifaddr en0` 으로 본다(예: http://192.168.1.3:3000). 화면(wui)만 바깥에 열리고 api 는 이 컴퓨터 안에서만 듣는다. 이 컴퓨터에서만 쓰려면 `DEVELOP_WUI_HOST=127.0.0.1` 로 바꾼다. macOS 방화벽이 켜져 있으면 처음 한 번 Docker 의 수신을 허용한다.

멈출 때는 `sh script/develop/docker-compose-down.sh` 를 실행한다. DB 는 `postgres_data` 볼륨에 남는다.

## 배포

운영은 [Openship](https://openship.io) 으로 띄운다. `.docker/docker-compose.production.yml` 은 `env_file` 없이 모든 값을 `${PRODUCTION_*}` 로 받으므로, Openship 프로젝트의 환경변수가 그 자리를 채운다.

처음 한 번 Openship Cloud 에 로그인하고 프로젝트를 만든 뒤 compose 위치를 알려 준다. 로그인은 브라우저에 열리는 https://app.openship.io/settings 에서 Personal Access Token 을 만들어 붙여 넣는다. Cloud 가 저장소를 받을 수 있도록 같은 화면에서 GitHub 를 연결해 둔다.

```sh
npm i -g openship
openship login --api-url https://api.openship.io --dashboard-url https://app.openship.io
openship project create --name personal-research --type services --git-owner gunhe17 --git-repo personal-research --git-branch main
openship api /projects/<프로젝트 id> -X PATCH -d '{"composePath": ".docker/docker-compose.production.yml"}'
```

환경변수를 넣고 배포한다.

```sh
sh script/production/openship-env.sh <프로젝트 id>
openship deploy --project <프로젝트 id> --watch
```

`openship-env.sh` 는 `.env/.env.production` 이 없으면 예시에서 만들고 DB 비밀번호, agent 토큰, 암호화 키를 무작위 값으로 채운 뒤, 비밀이 아닌 값과 비밀 값(`*PASSWORD*` `*KEY*` `*TOKEN*`, `--secret`)을 나눠 `openship project env set` 으로 넣는다. 배포에 쓴 `.env/.env.production` 은 이 컴퓨터에 그대로 남으며 git 은 무시한다. 지우면 운영 DB 비밀번호와 암호화 키를 잃으므로 지우지 않는다.

Openship 없이 이 컴퓨터에서 운영 구성을 띄울 때는 `sh script/production/docker-compose-up.sh` 를 쓴다.

## 로그인

화면의 로그인 창에 만든 이메일과 비밀번호로 들어간다. 그다음 모델 요금제를 연결한다. 오른쪽 위 톱니바퀴 → Models → 제공사(OpenAI, Anthropic, xAI) → `Log in`. 화면의 안내대로 브라우저에서 승인하면 끝난다. ChatGPT 계정은 `gpt-5.6-terra` 와 `gpt-5.6-luna` 만 쓸 수 있다. 기본값은 `gpt-5.6-terra` 다.

## 쓰기

- 홈 입력창에서 `ask` 로 질문하거나, `collect` 로 URL 이나 arXiv id 를 넣어 수집한다.
- 왼쪽 사이드바에서 대화, 수집 문서, space 를 연다.

