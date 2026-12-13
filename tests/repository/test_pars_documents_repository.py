from datetime import date

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from shared.config.db.models import Case, ParsDocument
from shared.core.repository.pars_documents_repository import (
    ParsDocumentAlchemyRepository,
)


@pytest.mark.asyncio
async def test_add_and_get_document(session: AsyncSession, case: Case):
    repo = ParsDocumentAlchemyRepository(session)
    doc = ParsDocument(
        id_case=case.id,
        date=date(2024, 2, 1),
        declarer="Суд",
        document="Определение",
        status="not_sent",
    )

    saved = await repo.add_document(doc)
    assert saved is not None

    loaded = await repo.get_document(saved.id)
    assert loaded is not None
    assert loaded.document == "Определение"


@pytest.mark.asyncio
async def test_exists_document(session: AsyncSession, case: Case):
    repo = ParsDocumentAlchemyRepository(session)
    doc = ParsDocument(
        id_case=case.id,
        date=date(2024, 2, 1),
        declarer="Суд",
        document="Определение",
    )
    await repo.add_document(doc)

    assert (
        await repo.exists_document(case.id, date(2024, 2, 1), "Суд", "Определение")
        is True
    )
    assert (
        await repo.exists_document(case.id, date(2024, 2, 1), "Суд", "Другое") is False
    )


@pytest.mark.asyncio
async def test_get_documents_by_case_paginated(session: AsyncSession, case: Case):
    repo = ParsDocumentAlchemyRepository(session)
    for i in range(5):
        await repo.add_document(
            ParsDocument(
                id_case=case.id,
                date=date(2024, 3, i + 1),
                declarer="Суд",
                document=f"doc-{i}",
            )
        )

    docs, total = await repo.get_documents_by_case(case.id, page=1, size=2)
    assert total == 5
    assert len(docs) == 2


@pytest.mark.asyncio
async def test_get_by_status_update_delete(session: AsyncSession, case: Case):
    repo = ParsDocumentAlchemyRepository(session)
    saved = await repo.add_document(
        ParsDocument(
            id_case=case.id,
            date=date(2024, 4, 1),
            declarer="Суд",
            document="doc",
            status="not_sent",
        )
    )

    by_status = await repo.get_documents_by_status("not_sent")
    assert any(d.id == saved.id for d in by_status)

    updated = await repo.update_document(saved.id, status="sent")
    assert updated is not None
    assert updated.status == "sent"

    assert await repo.delete_document(saved.id) is True
    assert await repo.get_document(saved.id) is None
    assert await repo.delete_document(saved.id) is False
