from datetime import date

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from shared.config.db.models import (
    Account,
    Address,
    Bank,
    Case,
    Debtor,
    DebtorType,
    MailAddress,
    Region,
    User,
)
from shared.core.repository.debtor_repository import DebtorAlchemyRepository


async def _create_bank(session: AsyncSession) -> Bank:
    region = Region(region_name="Московская область", city="Москва")
    address = Address(street="Тверская", house="1")
    session.add_all([region, address])
    await session.flush()
    mail = MailAddress(mail_index=101000, region_id=region.id, address_id=address.id)
    session.add(mail)
    await session.flush()
    bank = Bank(name="ТестБанк", mail_address_id=mail.id)
    session.add(bank)
    await session.commit()
    await session.refresh(bank)
    return bank


@pytest.mark.asyncio
async def test_add_debtor(session: AsyncSession):
    repo = DebtorAlchemyRepository(session)
    debtor = Debtor(name="Петров Пётр Петрович", debtor_type=DebtorType.PHYSICAL)

    saved = await repo.add_debtor(debtor)

    assert saved is not None
    assert saved.id is not None


@pytest.mark.asyncio
async def test_get_short_debtor(
    session: AsyncSession, user: User, debtor: Debtor, case: Case
):
    repo = DebtorAlchemyRepository(session)

    found = await repo.get_short_debtor(user_id=user.id, debtor_id=debtor.id)
    assert found is not None
    assert found.id == debtor.id

    missing = await repo.get_short_debtor(user_id=999, debtor_id=debtor.id)
    assert missing is None


@pytest.mark.asyncio
async def test_get_debtor_for_parsing(session: AsyncSession, debtor: Debtor):
    repo = DebtorAlchemyRepository(session)

    found = await repo.get_debtor_for_parsing(debtor.id)
    assert found is not None
    assert found.id == debtor.id

    missing = await repo.get_debtor_for_parsing(99999)
    assert missing is None


@pytest.mark.asyncio
async def test_get_debtor_with_user_filter(
    session: AsyncSession, user: User, debtor: Debtor, case: Case
):
    repo = DebtorAlchemyRepository(session)

    found = await repo.get_debtor(user_id=user.id, debtor_id=debtor.id)
    assert found is not None
    assert found.id == debtor.id

    alien = await repo.get_debtor(user_id=999, debtor_id=debtor.id)
    assert alien is None


@pytest.mark.asyncio
async def test_get_debtor_accounts(session: AsyncSession, debtor: Debtor):
    bank = await _create_bank(session)
    account = Account(
        number="40817810000000000001", debtor_id=debtor.id, bank_id=bank.id
    )
    session.add(account)
    await session.commit()

    repo = DebtorAlchemyRepository(session)
    accounts = await repo.get_debtor_accounts(debtor.id)

    assert len(accounts) == 1
    assert accounts[0].number == "40817810000000000001"
    assert accounts[0].bank.name == "ТестБанк"


@pytest.mark.asyncio
async def test_update_debtor(session: AsyncSession, debtor: Debtor):
    repo = DebtorAlchemyRepository(session)
    debtor.name = "Сидоров Сидор Сидорович"
    debtor.birthday = date(1985, 5, 5)

    updated = await repo.update_debtor(debtor)

    assert updated is not None
    assert updated.name == "Сидоров Сидор Сидорович"
    assert updated.birthday == date(1985, 5, 5)


@pytest.mark.asyncio
async def test_delete_debtor_not_found(session: AsyncSession):
    repo = DebtorAlchemyRepository(session)

    ok = await repo.delete_debtor(user_id=1, debtor_id=99999)
    assert ok is False


@pytest.mark.asyncio
async def test_delete_debtor_success(
    session: AsyncSession, user: User, debtor: Debtor, case: Case
):
    # SQLite без PRAGMA foreign_keys позволяет удалить должника при наличии дела
    repo = DebtorAlchemyRepository(session)
    ok = await repo.delete_debtor(user_id=user.id, debtor_id=debtor.id)
    assert ok is True
    assert await session.get(Debtor, debtor.id) is None
