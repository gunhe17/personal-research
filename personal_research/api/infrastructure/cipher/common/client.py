from __future__ import annotations

from abc import ABC, abstractmethod


# #
# cipher

class Cipher(ABC):
    @abstractmethod
    def encrypt(self, *, value: str) -> str: ...

    @abstractmethod
    def decrypt(self, *, value: str) -> str: ...
