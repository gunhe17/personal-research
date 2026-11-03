from __future__ import annotations

from dataclasses import dataclass

from personal_research.api.core.event import Event as CoreEvent
from personal_research.api.core.validate import typecheck
from personal_research.api.core.value_object import Act as CoreAct

from personal_research.api.domain.setting.setting import Setting


@dataclass(frozen=True, kw_only=True)
class SettingEvent(CoreEvent[Setting]):

    # #
    # factory

    @classmethod
    @typecheck
    def created(cls, *, setting: Setting) -> tuple["SettingEvent", Setting]:
        return cls(act=CoreAct.created(), entity=setting, payload=cls._payload(setting), by_factory=True), setting

    @classmethod
    @typecheck
    def read(cls, *, setting: Setting) -> tuple["SettingEvent", Setting]:
        return cls(act=CoreAct.read(), entity=setting, payload=cls._payload(setting), by_factory=True), setting

    @classmethod
    @typecheck
    def updated(cls, *, setting: Setting) -> tuple["SettingEvent", Setting]:
        return cls(act=CoreAct.updated(), entity=setting, payload=cls._payload(setting), by_factory=True), setting

    @classmethod
    @typecheck
    def deleted(cls, *, setting: Setting) -> tuple["SettingEvent", Setting]:
        return cls(act=CoreAct.deleted(), entity=setting, payload=cls._payload(setting), by_factory=True), setting

    # #
    # payload

    @staticmethod
    def _payload(setting: Setting) -> dict:
        return {"account_id": str(setting.account_id), "kind": setting.kind.to_str()}
