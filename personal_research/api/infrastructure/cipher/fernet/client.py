from __future__ import annotations

from cryptography.fernet import Fernet as CryptographyFernet
from cryptography.fernet import InvalidToken

from personal_research.api.config import get_encryption_config
from personal_research.api.infrastructure.cipher.common.client import Cipher
from personal_research.api.infrastructure.cipher.common.exception import DecryptError
from personal_research.api.infrastructure.cipher.common.exception import KeyInvalidError


# #
# fernet

class Fernet(Cipher):
    def __init__(self, key: str):
        try:
            self._fernet = CryptographyFernet(key.encode("ascii"))

        except (ValueError, UnicodeEncodeError):
            raise KeyInvalidError()

    def encrypt(self, *, value: str) -> str:
        return self._fernet.encrypt(value.encode("utf-8")).decode("ascii")

    def decrypt(self, *, value: str) -> str:
        try:
            return self._fernet.decrypt(value.encode("ascii")).decode("utf-8")

        except (InvalidToken, ValueError) as exc:
            raise DecryptError(reason=type(exc).__name__)

    async def check(self) -> None:
        self.decrypt(value=self.encrypt(value="check"))


# #
# client

fernet = Fernet(get_encryption_config().ENCRYPTION_KEY)
