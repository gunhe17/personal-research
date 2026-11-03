from __future__ import annotations

from personal_research.api.infrastructure.common.exception import InfrastructureDevelopError


# #
# base

class CipherError(InfrastructureDevelopError):
    ...


# #
# develop

class KeyInvalidError(CipherError):
    def __init__(self):
        super().__init__(key="cipher_key_invalid", params={}, code=500)


class DecryptError(CipherError):
    def __init__(self, reason: str):
        super().__init__(key="cipher_decrypt_failed", params={"reason": reason}, code=500)
