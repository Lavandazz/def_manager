import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from shared.config.db.models import (
    Account,
    Address,
    Bank,
    Debtor,
    MailAddress,
    Region,
    ResidentialAddress,
)
from shared.core.repository.account_repository import AccountRepository
from shared.core.repository.address_repository import (
    AddressRepository,
    ResidentialAddressRepository,
)
from shared.core.repository.bank_repository import BankRepository
from shared.core.repository.region_repository import RegionRepository
from shared.core.repository.sro_repository import SroAlchemyRepository
from shared.config.db.models import Sro


@pytest.mark.asyncio
async def test_region_crud(session: AsyncSession):
    repo = RegionRepository(session)

    region = await repo.create_region(
        Region(region_name="Ленинградская область", city="Санкт-Петербург")
    )
    await session.commit()

    assert region.id is not None
    assert await repo.get(region.id) is not None
    assert len(await repo.all()) == 1

    found = await repo.get_region("Санкт-Петербург", "Ленинградская область")
    assert found is not None
    assert found.id == region.id

    assert await repo.get_region("Санкт-Петербург", None) is None


@pytest.mark.asyncio
async def test_address_and_mail(session: AsyncSession):
    region_repo = RegionRepository(session)
    address_repo = AddressRepository(session)

    region = await region_repo.create_region(Region(region_name=None, city="Казань"))
    address = await address_repo.create_address(
        Address(street="Баумана", house="10", building="1")
    )
    mail = await address_repo.create_mail_address(
        MailAddress(mail_index=420111, region_id=region.id, address_id=address.id)
    )
    await session.commit()

    assert mail.id is not None


@pytest.mark.asyncio
async def test_residential_address(session: AsyncSession):
    region_repo = RegionRepository(session)
    address_repo = AddressRepository(session)
    ra_repo = ResidentialAddressRepository(session)

    region = await region_repo.create_region(Region(city="Тверь"))
    address = await address_repo.create_address(Address(street="Советская", house="5"))
    ra = await ra_repo.create_address(
        ResidentialAddress(region_id=region.id, address_id=address.id, flat=12)
    )
    await session.commit()

    loaded = await ra_repo.get(ra.id)
    assert loaded is not None
    assert loaded.flat == 12
    assert loaded.region.city == "Тверь"

    all_ra = await ra_repo.all_with_relations()
    assert len(all_ra) == 1


@pytest.mark.asyncio
async def test_bank_and_account(session: AsyncSession, debtor: Debtor):
    region_repo = RegionRepository(session)
    address_repo = AddressRepository(session)
    bank_repo = BankRepository(session)
    account_repo = AccountRepository(session)

    region = await region_repo.create_region(Region(city="Москва"))
    address = await address_repo.create_address(Address(street="Арбат", house="1"))
    mail = await address_repo.create_mail_address(
        MailAddress(mail_index=119002, region_id=region.id, address_id=address.id)
    )
    bank = await bank_repo.create_bank(Bank(name="Сбер", mail_address_id=mail.id))
    await session.commit()

    assert await bank_repo.get_by_id(bank.id) is not None
    assert (await bank_repo.get_by_name("Сбер")).id == bank.id
    assert len(await bank_repo.list_all()) == 1

    account = await account_repo.create_account(
        Account(number="40817810000000000002", debtor_id=debtor.id, bank_id=bank.id)
    )
    await session.commit()

    assert (await account_repo.get_by_id(account.id)).number.endswith("0002")
    listed = await account_repo.list_by_debtor(debtor.id)
    assert len(listed) == 1

    await account_repo.delete_account(account)
    await session.commit()
    assert await account_repo.get_by_id(account.id) is None


@pytest.mark.asyncio
async def test_sro_repository(session: AsyncSession):
    repo = SroAlchemyRepository(session)
    sro = Sro(name="Тестовое СРО", inn="7700000000")

    saved = await repo.add_sro(sro)
    assert saved is not None

    by_id = await repo.get_sro_by_id(saved.id)
    assert by_id.name == "Тестовое СРО"

    all_sro = await repo.get_all_sro()
    assert len(all_sro) == 1

    await repo.update_sro(saved.id, phone="+79990001122")
    await session.commit()
    refreshed = await repo.get_sro_by_id(saved.id)
    assert refreshed.phone == "+79990001122"


@pytest.mark.asyncio
async def test_sro_delete(session: AsyncSession):
    repo = SroAlchemyRepository(session)
    sro = await repo.add_sro(Sro(name="Удаляемое СРО", inn="7800000001"))

    assert await repo.delete_sro(sro.id) is True
    assert await repo.get_sro_by_id(sro.id) is None
    assert await repo.delete_sro(sro.id) is False
