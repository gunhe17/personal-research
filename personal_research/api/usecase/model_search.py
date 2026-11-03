from __future__ import annotations

from personal_research.api.core.usecase import In as CoreIn
from personal_research.api.core.usecase import Out as CoreOut
from personal_research.api.core.validate import typecheck

from personal_research.api.config import get_model_config

from personal_research.api.domain.setting.provider import Provider


# #
# input

class Input(CoreIn):
    pass


# #
# output

class Output(CoreOut):
    pass


# #
# usecase

@typecheck
def run(*, input: Input) -> Output:
    # search
    default = get_model_config().CODEX_MODEL
    providers = [
        {
            "id": provider.to_str(),
            "label": provider.label(),
            "models": provider.models(),
            "model": next((m["id"] for m in provider.models() if m["id"] == default), provider.models()[0]["id"]),
        }
        for provider in Provider.all()
    ]

    # return
    return Output(
        data={
            "default": {"provider": providers[0]["id"], "model": providers[0]["model"]},
            "providers": providers,
        },
        event=[],
    )


# #
# cli

if __name__ == "__main__":
    print(
        run(
            input=Input(),
        )
    )
