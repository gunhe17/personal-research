from __future__ import annotations

from personal_research.api.core.validate import typecheck

from personal_research.api.domain.collected.collected_repository import CollectedRepository
from personal_research.api.domain.collected.content.language import Language


# #
# usecase

@typecheck
async def run(*, session) -> tuple[list[str], int, int]:
    # find
    collected = await CollectedRepository.list_by_path(
        session=session,
    )
    english = {
        c.path.to_str(): c.editions.version(language=Language.eng())
        for c in collected if c.editions.version(language=Language.eng())
    }
    korean = {
        c.path.to_str(): c.editions.version(language=Language.kor())
        for c in collected if c.editions.version(language=Language.kor())
    }

    # check
    problems = []
    for path, number in sorted(korean.items()):
        if path not in english:
            problems.append(f"원문 없음: kor {path}")
        elif number < english[path]:
            problems.append(f"번역 낡음: {path} (번역 {number}판, 현재 {english[path]}판)")
    problems += [
        f"원문 없는 메타: {c.path.to_str()}"
        for c in collected if c.path.to_str() not in english and c.path.is_document()
    ]

    return problems, len(english), len(korean)
