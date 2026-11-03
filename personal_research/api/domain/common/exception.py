from __future__ import annotations

from personal_research.api.core.exception import ClientError as CoreClientError


# #
# base

class DomainClientError(CoreClientError):
    ...


# #
# validation

class InvalidError(DomainClientError):
    def __init__(self, target: str = "값"):
        super().__init__(key="invalid", params={"target": target}, code=400)


class InvalidFormatError(DomainClientError):
    def __init__(self, target: str = "값"):
        super().__init__(key="invalid_format", params={"target": target}, code=400)


# #
# lookup

class NotFoundError(DomainClientError):
    def __init__(self, target: str, identifier: str):
        super().__init__(key="not_found", params={"target": target, "identifier": identifier}, code=404)


# #
# uniqueness

class AlreadyExistsError(DomainClientError):
    def __init__(self, target: str, identifier: str):
        super().__init__(key="already_exists", params={"target": target, "identifier": identifier}, code=409)


# #
# auth

class InvalidCredentialError(DomainClientError):
    def __init__(self):
        super().__init__(key="invalid_credential", params={}, code=401)


class UnauthorizedError(DomainClientError):
    def __init__(self):
        super().__init__(key="unauthorized", params={}, code=401)


class ForbiddenError(DomainClientError):
    def __init__(self):
        super().__init__(key="forbidden", params={}, code=403)


# #
# account

class PasswordTooShortError(DomainClientError):
    def __init__(self, minimum: int):
        super().__init__(key="password_too_short", params={"minimum": minimum}, code=400)


class SelfDeleteError(DomainClientError):
    def __init__(self):
        super().__init__(key="account_self_delete", params={}, code=400)


# #
# setting

class ProviderUnknownError(DomainClientError):
    def __init__(self):
        super().__init__(key="provider_unknown", params={}, code=400)


class MethodAddDeniedError(DomainClientError):
    def __init__(self):
        super().__init__(key="method_add_denied", params={}, code=400)


class MethodRemoveDeniedError(DomainClientError):
    def __init__(self):
        super().__init__(key="method_remove_denied", params={}, code=400)


class MethodOrderInvalidError(DomainClientError):
    def __init__(self):
        super().__init__(key="method_order_invalid", params={}, code=400)


class MethodEnabledInvalidError(DomainClientError):
    def __init__(self):
        super().__init__(key="method_enabled_invalid", params={}, code=400)


class MethodNoneEnabledError(DomainClientError):
    def __init__(self):
        super().__init__(key="method_none_enabled", params={}, code=400)


class MethodKeyDeniedError(DomainClientError):
    def __init__(self):
        super().__init__(key="method_key_denied", params={}, code=400)


class MethodLoginDeniedError(DomainClientError):
    def __init__(self):
        super().__init__(key="method_login_denied", params={}, code=400)


class CredentialBrokenError(DomainClientError):
    def __init__(self, label: str):
        super().__init__(key="credential_broken", params={"label": label}, code=400)


# #
# conversation

class QuestionInvalidError(DomainClientError):
    def __init__(self):
        super().__init__(key="question_invalid", params={}, code=400)


class ContextInvalidError(DomainClientError):
    def __init__(self):
        super().__init__(key="context_invalid", params={}, code=400)


class MaterialKindDeniedError(DomainClientError):
    def __init__(self):
        super().__init__(key="material_kind_denied", params={}, code=400)


class MaterialTextMissingError(DomainClientError):
    def __init__(self):
        super().__init__(key="material_text_missing", params={}, code=400)


class SpaceDeletedError(DomainClientError):
    def __init__(self):
        super().__init__(key="space_deleted", params={}, code=400)


class RestoreTargetInvalidError(DomainClientError):
    def __init__(self):
        super().__init__(key="restore_target_invalid", params={}, code=400)


class CodexMissingError(DomainClientError):
    def __init__(self):
        super().__init__(key="codex_missing", params={}, code=400)


class SkillsUnavailableError(DomainClientError):
    def __init__(self, reason: str):
        super().__init__(key="skills_unavailable", params={"reason": reason}, code=502)


# #
# collected

class TranslationCredentialMissingError(DomainClientError):
    def __init__(self):
        super().__init__(key="translation_credential_missing", params={}, code=400)


class TranslationMissingError(DomainClientError):
    def __init__(self, reason: str):
        super().__init__(key="translation_missing", params={"reason": reason}, code=400)


class SyncedDocumentError(DomainClientError):
    def __init__(self, url: str):
        super().__init__(key="collected_synced", params={"url": url}, code=400)
