from __future__ import annotations

from starlette.responses import JSONResponse

from personal_research.api.usecase import system_check


# #
# query

async def get_health() -> JSONResponse:
    checked = system_check.run(
        input=system_check.Input(),
    )
    return JSONResponse(status_code=200, content=checked.to_dict())
