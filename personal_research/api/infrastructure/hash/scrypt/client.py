from __future__ import annotations

import hashlib
import hmac
import secrets

from personal_research.api.infrastructure.hash.common.client import Hash
from personal_research.api.infrastructure.hash.common.exception import VerifyError


# #
# scrypt

class Scrypt(Hash):
    def hash(self, *, value: str) -> str:
        salt = secrets.token_bytes(16)
        key = self._derive(value=value, salt=salt)
        return f"scrypt${salt.hex()}${key.hex()}"

    def verify(self, *, hash: str, value: str) -> bool:
        # format
        parts = hash.split("$")
        if len(parts) != 3 or parts[0] != "scrypt":
            return False

        # derive
        try:
            found = self._derive(value=value, salt=bytes.fromhex(parts[1]))

        except ValueError as exc:
            raise VerifyError(reason=str(exc))

        return hmac.compare_digest(found.hex(), parts[2])

    @staticmethod
    def _derive(*, value: str, salt: bytes) -> bytes:
        return hashlib.scrypt(value.encode("utf-8"), salt=salt, n=2**14, r=8, p=1)


# #
# client

scrypt = Scrypt()
