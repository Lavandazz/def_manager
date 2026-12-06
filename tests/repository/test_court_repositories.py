from datetime import date

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from shared.config.db.models import Case, Court, CourtSession, User
from shared.core.repository.court_repository import CourtRepository
from shared.core.repository.court_session_repositoty import (
    CourtSessionAlchemyRepository,
)


@pytest.mark.asyncio
async def test_get_or_create_court(session: AsyncSession):
    repo = CourtRepository(session)

    first = await repo.get_or_create_court("АС г. Москвы")
    assert first is not None
    assert first.name == "АС г. Москвы"

    second = await repo.get_or_create_court("АС г. Москвы")
    assert second is not None
    assert second.id == first.id


@pytest.mark.asyncio
async def test_court_session_add_get_exists(
    session: AsyncSession, user: User, case: Case
):
    court_repo = CourtRepository(session)
    court = await court_repo.get_or_create_court("АС Московской области")
    assert court is not None

    session_repo = CourtSessionAlchemyRepository(session)
    cs = CourtSession(
        id_case=case.id,
        court_id=court.id,
        date_court=date(2024, 6, 1),
        time_court="10:00",
        hall_court="1",
    )
    saved = await session_repo.add_court(cs)
    assert saved is not None

    sessions = await session_repo.get_courts(user.id)
    assert len(sessions) == 1
    assert sessions[0].id_case == case.id

    by_case = await session_repo.get_court(case.id)
    assert len(by_case) == 1

    exists = await session_repo.exists_court_session(
        case_id=case.id,
        court_id=court.id,
        date_court=date(2024, 6, 1),
        time_court="10:00",
        hall_court="1",
    )
    assert exists is True

    missing = await session_repo.exists_court_session(
        case_id=case.id,
        court_id=court.id,
        date_court=date(2024, 6, 2),
        time_court="10:00",
        hall_court="1",
    )
    assert missing is False


@pytest.mark.asyncio
async def test_get_court_by_name(session: AsyncSession):
    repo = CourtRepository(session)

    created = await repo.get_or_create_court("АС Ленинградской области")
    found = await repo.get_court("АС Ленинградской области")

    assert found is not None
    assert found.id == created.id


@pytest.mark.asyncio
async def test_update_and_delete_old_court_sessions(
    session: AsyncSession, user: User, case: Case
):
    court_repo = CourtRepository(session)
    court = await court_repo.get_or_create_court("АС для удаления")
    session_repo = CourtSessionAlchemyRepository(session)

    old_session = CourtSession(
        id_case=case.id,
        court_id=court.id,
        date_court=date(2024, 1, 1),
        time_court="09:00",
        hall_court="1",
    )
    await session_repo.add_court(old_session)

    old_session.hall_court = "Обновленный зал"
    updated = await session_repo.update(old_session)
    assert updated is not None
    assert updated.hall_court == "Обновленный зал"

    deleted = await session_repo.delete(date(2024, 2, 1))
    assert deleted == 1

    remaining = await session_repo.get_court(case.id)
    assert remaining == []
