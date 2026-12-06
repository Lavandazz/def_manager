from datetime import date

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from shared.config.db.models import Case, Debtor, DebtorType, ParsDocument, User
from shared.core.repository.case_repository import CaseAlchemyRepository


@pytest.mark.asyncio
async def test_add_and_get_case(session: AsyncSession, user: User, debtor: Debtor):
    repo = CaseAlchemyRepository(session)
    new_case = Case(
        number_case="A41-99999/2024",
        id_user=user.id,
        debtor_id=debtor.id,
        debtor_name=debtor.name,
        status=0,
    )

    saved = await repo.add_case(new_case)
    assert saved is not None
    assert saved.id is not None

    loaded = await repo.get_case(saved.id)
    assert loaded is not None
    assert loaded.number_case == "A41-99999/2024"
    assert loaded.debtor is not None
    assert loaded.debtor.id == debtor.id


@pytest.mark.asyncio
async def test_get_case_for_documents(session: AsyncSession, case: Case):
    repo = CaseAlchemyRepository(session)

    loaded = await repo.get_case_for_documents(case.id)

    assert loaded is not None
    assert loaded.id == case.id
    assert loaded.debtor is not None


@pytest.mark.asyncio
async def test_get_case_by_number(session: AsyncSession, case: Case):
    repo = CaseAlchemyRepository(session)

    loaded = await repo.get_case_by_number(case.number_case)

    assert loaded is not None
    assert loaded.id == case.id


@pytest.mark.asyncio
async def test_get_case_documents_paginated(session: AsyncSession, case: Case):
    repo = CaseAlchemyRepository(session)
    for i in range(3):
        session.add(
            ParsDocument(
                id_case=case.id,
                date=date(2024, 1, i + 1),
                declarer="Суд",
                document=f"doc-{i}",
                status="not_sent",
            )
        )
    await session.commit()

    documents, total = await repo.get_case_documents_paginated(case.id, page=1, size=2)

    assert total == 3
    assert len(documents) == 2
    # сортировка по дате desc
    assert documents[0].date >= documents[1].date


@pytest.mark.asyncio
async def test_get_cases_by_user(session: AsyncSession, user: User, case: Case):
    repo = CaseAlchemyRepository(session)

    cases = await repo.get_cases_by_user(user.id)

    assert len(cases) == 1
    assert cases[0].id == case.id


@pytest.mark.asyncio
async def test_get_cases_by_type(
    session: AsyncSession, user: User, case: Case, debtor: Debtor
):
    repo = CaseAlchemyRepository(session)

    cases = await repo.get_cases_by_type(user.id, DebtorType.PHYSICAL)
    assert len(cases) == 1

    empty = await repo.get_cases_by_type(user.id, DebtorType.LEGAL)
    assert empty == []


@pytest.mark.asyncio
async def test_find_case_by_number(session: AsyncSession, case: Case):
    repo = CaseAlchemyRepository(session)

    found = await repo.find_case_by_number(case.number_case)
    assert found.id == case.id


@pytest.mark.asyncio
async def test_get_cases_only_active(session: AsyncSession, user: User, debtor: Debtor):
    repo = CaseAlchemyRepository(session)
    active = Case(
        number_case="A40-11111/2024",
        id_user=user.id,
        debtor_id=debtor.id,
        status=0,
    )
    deleted = Case(
        number_case="A40-22222/2024",
        id_user=user.id,
        debtor_id=debtor.id,
        status=1,
    )
    session.add_all([active, deleted])
    await session.commit()

    numbers = await repo.get_cases()

    assert "A40-11111/2024" in numbers
    assert "A40-22222/2024" not in numbers


@pytest.mark.asyncio
async def test_update_case(session: AsyncSession, case: Case):
    repo = CaseAlchemyRepository(session)

    await repo.update_case(case.id, link="https://example.com/case")
    await session.commit()

    loaded = await session.get(Case, case.id)
    assert loaded.link == "https://example.com/case"


@pytest.mark.asyncio
async def test_update_link_and_date(session: AsyncSession, case: Case):
    repo = CaseAlchemyRepository(session)

    updated = await repo.update_link(case.id, "https://kad.arbitr.ru/1")
    assert updated is not None
    assert updated.link == "https://kad.arbitr.ru/1"

    updated_date = await repo.update_date(case.id, date(2025, 1, 10))
    assert updated_date is not None
    assert updated_date.date_case == date(2025, 1, 10)

    missing = await repo.update_link(99999, "x")
    assert missing is None


@pytest.mark.asyncio
async def test_delete_case_soft(session: AsyncSession, case: Case):
    repo = CaseAlchemyRepository(session)

    ok = await repo.delete_case(user_id=case.id_user, case_id=case.id)
    await session.commit()
    assert ok is True

    loaded = await session.get(Case, case.id)
    assert loaded.status == 1

    again = await repo.delete_case(user_id=case.id_user, case_id=case.id)
    assert again is False
