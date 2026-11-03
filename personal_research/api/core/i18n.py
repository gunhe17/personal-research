from __future__ import annotations

from enum import StrEnum


# #
# locale

class Locale(StrEnum):
    KO = "ko"
    EN = "en"


# #
# catalog

_CATALOG = {
    "invalid": {
        Locale.KO: "{target} 타입이 올바르지 않습니다",
        Locale.EN: "{target} has an invalid type",
    },
    "invalid_format": {
        Locale.KO: "{target} 형식이 올바르지 않습니다",
        Locale.EN: "{target} has an invalid format",
    },
    "not_found": {
        Locale.KO: "{target} 찾을 수 없습니다 (식별자: {identifier})",
        Locale.EN: "{target} not found (identifier: {identifier})",
    },
    "already_exists": {
        Locale.KO: "{target} 이미 존재합니다 (식별자: {identifier})",
        Locale.EN: "{target} already exists (identifier: {identifier})",
    },
    "unauthorized": {
        Locale.KO: "로그인이 필요합니다",
        Locale.EN: "Login required",
    },
    "forbidden": {
        Locale.KO: "권한이 없습니다",
        Locale.EN: "Permission denied",
    },
    "unique_violation": {
        Locale.KO: "이미 존재합니다",
        Locale.EN: "Already exists",
    },
    "database_error": {
        Locale.KO: "DB 실패 (작업: {operation}, 원인: {reason})",
        Locale.EN: "DB failed (operation: {operation}, reason: {reason})",
    },
    "listen_error": {
        Locale.KO: "LISTEN 실패 (작업: {operation}, 원인: {reason})",
        Locale.EN: "LISTEN failed (operation: {operation}, reason: {reason})",
    },
    "hash_verify_failed": {
        Locale.KO: "hash verify 실패 (원인: {reason})",
        Locale.EN: "hash verify failed (reason: {reason})",
    },
    "hash_unsupported": {
        Locale.KO: "hash {operation} 미지원",
        Locale.EN: "hash {operation} not supported",
    },
    "cipher_key_invalid": {
        Locale.KO: "ENCRYPTION_KEY 가 없거나 올바르지 않음 (조치: .env 의 ENCRYPTION_KEY 를 넣고 다시 띄우기)",
        Locale.EN: "ENCRYPTION_KEY missing or invalid (action: set ENCRYPTION_KEY in .env and restart)",
    },
    "cipher_decrypt_failed": {
        Locale.KO: "복호화 실패 (원인: {reason})",
        Locale.EN: "decrypt failed (reason: {reason})",
    },
    "no_work_registered": {
        Locale.KO: "등록된 work 없음 (식별자: {name})",
        Locale.EN: "no work registered (identifier: {name})",
    },
    "work_failed": {
        Locale.KO: "work 처리 실패 (작업: {channel}, 원인: {reason})",
        Locale.EN: "work processing failed (operation: {channel}, reason: {reason})",
    },

    # collected
    "source_translation_mismatch": {
        Locale.KO: "번역본 구조가 원문과 다릅니다 (원인: {reason})",
        Locale.EN: "Translation structure differs from the original (reason: {reason})",
    },
    "source_fetch_failed": {
        Locale.KO: "원문 받기 실패 (식별자: {url}, 원인: {reason})",
        Locale.EN: "fetching the original failed (identifier: {url}, reason: {reason})",
    },
    "source_tool_failed": {
        Locale.KO: "{tool} 실행 실패 (원인: {reason})",
        Locale.EN: "{tool} failed (reason: {reason})",
    },
    "translation_credential_missing": {
        Locale.KO: "Anthropic 에 쓸 수 있는 인증이 없습니다 (조치: 설정에서 Claude 로 로그인하거나 API 키를 넣어 주세요)",
        Locale.EN: "No usable Anthropic credential (action: log in with Claude or add an API key in settings)",
    },
    "collected_synced": {
        Locale.KO: "sync.sh 가 관리하는 문서인데 아직 받지 않았습니다 (식별자: {url}, 조치: sync.sh 실행)",
        Locale.EN: "Managed by sync but not collected yet (identifier: {url}, action: run sync.sh)",
    },
    "translation_missing": {
        Locale.KO: "번역본이 만들어지지 않았습니다 (원인: {reason})",
        Locale.EN: "No translation produced (reason: {reason})",
    },

    # conversation
    "model_unavailable": {
        Locale.KO: "{runner} {operation} 실패 (exit: {exit_code}, 원인: {detail})",
        Locale.EN: "{runner} {operation} failed (exit: {exit_code}, reason: {detail})",
    },
    "model_answer_invalid": {
        Locale.KO: "답변 형식이 올바르지 않습니다 (원인: {reason})",
        Locale.EN: "Answer has an invalid format (reason: {reason})",
    },
    "question_invalid": {
        Locale.KO: "질문을 1~10,000자로 입력해 주세요",
        Locale.EN: "Enter a question of 1 to 10,000 characters",
    },
    "context_invalid": {
        Locale.KO: "화면 상태나 주석이 올바르지 않습니다",
        Locale.EN: "The view state or annotations are invalid",
    },
    "material_kind_denied": {
        Locale.KO: "고칠 수 없는 자료 종류입니다",
        Locale.EN: "This material kind cannot be edited",
    },
    "material_text_missing": {
        Locale.KO: "제목과 본문이 필요합니다",
        Locale.EN: "A title and a body are required",
    },
    "space_deleted": {
        Locale.KO: "먼저 space 를 되살려 주세요",
        Locale.EN: "Restore the space first",
    },
    "restore_target_invalid": {
        Locale.KO: "되살릴 항목이 올바르지 않습니다",
        Locale.EN: "The item to restore is invalid",
    },
    "codex_missing": {
        Locale.KO: "codex CLI 가 없습니다",
        Locale.EN: "codex CLI is missing",
    },
    "skills_unavailable": {
        Locale.KO: "agent 에서 목록을 받지 못했습니다 (원인: {reason})",
        Locale.EN: "Could not get the list from the agent (reason: {reason})",
    },

    # account
    "agent_start_failed": {
        Locale.KO: "모델 CLI 실행 실패 (원인: {reason})",
        Locale.EN: "model CLI start failed (reason: {reason})",
    },
    "agent_timeout": {
        Locale.KO: "모델 CLI 시간 초과 (허용: {timeout}초)",
        Locale.EN: "model CLI timed out (allowed: {timeout}s)",
    },
    "agent_unreachable": {
        Locale.KO: "agent 컨테이너 연결 실패 (원인: {reason})",
        Locale.EN: "agent container unreachable (reason: {reason})",
    },
    "agent_rejected": {
        Locale.KO: "agent 실행 거부 (원인: {reason})",
        Locale.EN: "agent rejected the run (reason: {reason})",
    },
    "login_start_failed": {
        Locale.KO: "로그인 CLI 실행 실패 (원인: {reason})",
        Locale.EN: "login CLI start failed (reason: {reason})",
    },
    "login_url_missing": {
        Locale.KO: "로그인 주소를 받지 못했습니다 (원인: {output})",
        Locale.EN: "Did not receive a login URL (reason: {output})",
    },
    "login_pending_missing": {
        Locale.KO: "진행 중인 로그인이 없습니다",
        Locale.EN: "No login in progress",
    },
    "login_code_empty": {
        Locale.KO: "코드를 붙여 넣어 주세요",
        Locale.EN: "Paste the code",
    },
    "provider_unknown": {
        Locale.KO: "알 수 없는 제공사입니다",
        Locale.EN: "Unknown provider",
    },
    "method_add_denied": {
        Locale.KO: "추가할 수 없는 인증 수단입니다",
        Locale.EN: "This sign-in method cannot be added",
    },
    "method_remove_denied": {
        Locale.KO: "지울 수 없는 인증 수단입니다",
        Locale.EN: "This sign-in method cannot be removed",
    },
    "method_order_invalid": {
        Locale.KO: "순서가 올바르지 않습니다",
        Locale.EN: "The order is invalid",
    },
    "method_enabled_invalid": {
        Locale.KO: "사용 설정이 올바르지 않습니다",
        Locale.EN: "The enabled settings are invalid",
    },
    "method_none_enabled": {
        Locale.KO: "인증 수단을 하나 이상 켜 주세요",
        Locale.EN: "Turn on at least one sign-in method",
    },
    "method_key_denied": {
        Locale.KO: "API 키를 넣을 수 없는 수단입니다",
        Locale.EN: "This method does not take an API key",
    },
    "method_login_denied": {
        Locale.KO: "로그인할 수 없는 인증 수단입니다",
        Locale.EN: "This sign-in method cannot log in",
    },
    "credential_broken": {
        Locale.KO: "{label} 를 풀 수 없습니다. 설정에서 다시 입력해 주세요",
        Locale.EN: "Cannot decrypt {label}. Enter it again in settings",
    },
    "account_self_delete": {
        Locale.KO: "자기 계정은 지울 수 없습니다",
        Locale.EN: "You cannot delete your own account",
    },
    "invalid_credential": {
        Locale.KO: "이메일이나 비밀번호가 맞지 않습니다",
        Locale.EN: "Email or password does not match",
    },
    "password_too_short": {
        Locale.KO: "새 비밀번호는 {minimum}자 이상이어야 합니다",
        Locale.EN: "New password must be at least {minimum} characters",
    },
}


# #
# render

DEFAULT = Locale.KO

def render(*, key: str, params: dict, locale: Locale) -> str:
    templates = _CATALOG[key]
    template = templates.get(locale) or templates[DEFAULT]
    return template.format(**params)
