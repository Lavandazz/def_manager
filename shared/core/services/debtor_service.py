from dataclasses import dataclass

from shared.config.db.models import Account, Debtor
from shared.config.schemas.debtor_schema import DebtorDetailSchema
from shared.core.repository.debtor_repository import DebtorAlchemyRepository
from shared.core.services.account_service import AccountService
from shared.core.services.address_service import AddressService, ResidentialAddressService
from shared.core.services.region_service import RegionService


@dataclass
class DebtorDetail:
    debtor: Debtor
    accounts: list[Account]

class BaseDebtorService:
    """Отдельный класс для работы с парсером.
    Убраны лишние зависимости от аккаунтов и банков"""
    def __init__(
        self,
        repository: DebtorAlchemyRepository,
        region_service: RegionService,                    # для сохранения региона
        address_service: AddressService,                  # для сохранения адресов
        residential_service: ResidentialAddressService,   # для сохранения полного адреса регистрации
    ):
        self.repository = repository
        self.region_service = region_service
        self.address_service = address_service
        self.residential_service = residential_service
         
    async def _debtor_simple_fields(self, data: dict, debtor: Debtor):
        simple_fields = ["debtor_type", "name", "inn", "snils", "birthday"]
        for key in simple_fields:
            value = data.get(key)
            if value is not None:
                setattr(debtor, key, value)

    async def _birth_mode(self, data: dict, debtor: Debtor):
        birth_mode = data.get("birth_region_mode")
        if birth_mode == "existing":
            debtor.birth_region_id = data.get("birth_region_id")
        elif birth_mode == "new":
                    city = data.get("new_birth_region_city")
                    region_name = data.get("new_birth_region_name")
                    if city:
                        region = await self.region_service.get_or_create_region(
                            city=city,
                            region_name=region_name,
                        )
                        debtor.birth_region_id = region.id


    async def _residential_address(self, data: dict, debtor: Debtor):
        ra_mode = data.get("residential_address_mode")

        if ra_mode == "existing":
                    new_id = data.get("residential_address_id")
                    if new_id is not None:
                        # Если поле выбрано как пустое, то в бд ничего не меняем
                        # Присваиваем только не пустые значения
                        debtor.residential_address_id = new_id
        
        elif ra_mode == "new":
            # Получаем данные из формы
            street = data.get("new_ra_street")
            house = data.get("new_ra_house")
            city = data.get("new_ra_city")
            flat=int(data.get("new_ra_flat")) if data.get("new_ra_flat") else None

            if street and house and city:
                region = await self.region_service.get_or_create_region(
                    city=city,
                    region_name=data.get("new_ra_region_name"),
                )
                address = await self.address_service.create_address(
                    street=street,
                    house=house,
                    building=data.get("new_ra_building"),
                )
                ra = await self.residential_service.create_address(
                    region_id=region.id if region else None,
                    address_id=address.id,
                    flat=flat
                )
                debtor.residential_address_id = ra.id
    
    async def update_from_parsing(self, data: dict, debtor_id):
        """
        Обновление данных должника с сайта Кад Арбитр
        Передаем айди должника из парсера через case.debtor_id
        И поочередно обновляем  данные и сохраняем
        """
        debtor = await self.repository.get_debtor_for_parsing(debtor_id=debtor_id)
        if debtor is None:
            return None

        await self._debtor_simple_fields(data=data, debtor=debtor)
        await self._birth_mode(data=data, debtor=debtor)
        await self._residential_address(data=data, debtor=debtor)
        
        # 4. Сохранение
        return await self.repository.update_debtor(debtor)

         

class DebtorService(BaseDebtorService):
    def __init__(
        self,
        repository: DebtorAlchemyRepository,
        region_service: RegionService,                    # для сохранения региона
        address_service: AddressService,                  # для сохранения адресов
        residential_service: ResidentialAddressService,   # для сохранения полного адреса регистрации
        account_service: AccountService,                  # для сохранения банковских счетов
    ):
        self.repository = repository
        self.region_service = region_service
        self.address_service = address_service
        self.residential_service = residential_service
        self.account_service = account_service
        
    async def add_debtor(self, debtor):
        return await self.repository.add_debtor(debtor)

    async def get_short_debtor(self, user_id, debtor_id) -> Debtor | None:
        """Получение только информации о должнике, без связанных таблиц"""
        debtor = await self.repository.get_short_debtor(user_id, debtor_id)
        if debtor is None:
            return None
        return debtor

    async def get_debtor(self, user_id, debtor_id) -> DebtorDetail:
        """
        Получаем всю информацию по должнику: банки, счета, данные.
        # Для возврата обрабатываем в DebtorDetailSchema
        """
        debtor = await self.repository.get_debtor(user_id, debtor_id)

        if debtor is None:
            return None
        
        accounts = await self.repository.get_debtor_accounts(debtor_id)

        return DebtorDetail(debtor, accounts)

    # async def update_from_parsing(self, data: dict, debtor_id):
    #     """
    #     Обновление данных должника с сайта Кад Арбитр
    #     Передаем айди должника из парсера через case.debtor_id
    #     И поочередно обновляем  данные и сохраняем
    #     """
    #     debtor = await self.repository.get_debtor_for_parsing(debtor_id=debtor_id)
    #     if debtor is None:
    #         return None

    #     await self._debtor_simple_fields(data=data, debtor=debtor)
    #     await self._birth_mode(data=data, debtor=debtor)
    #     await self._residential_address(data=data, debtor=debtor)
        
    #     # 4. Сохранение
    #     return await self.repository.update_debtor(debtor)

    async def update_debtor(self, user_id: int, debtor_id: int, data: dict) -> Debtor | None:
        debtor = await self.repository.get_debtor(user_id=user_id, debtor_id=debtor_id)
        if debtor is None:
            return None

        await self._debtor_simple_fields(data=data, debtor=debtor)
        await self._birth_mode(data=data, debtor=debtor)
        await self._residential_address(data=data, debtor=debtor)
        
        accounts_data = data.get("accounts") or []

        await self.account_service.sync_accounts(
            debtor_id=debtor.id,
            accounts_data=accounts_data,
        )

        # 4. Сохранение
        return await self.repository.update_debtor(debtor)

    # async def update_debtor(self, user_id: int, debtor_id: int, data: dict) -> Debtor | None:
    #     debtor = await self.repository.get_debtor(user_id=user_id, debtor_id=debtor_id)
    #     if debtor is None:
    #         return None

    #     # 1. Простые поля
    #     simple_fields = ["debtor_type", "name", "inn", "snils", "birthday"]
    #     for key in simple_fields:
    #         value = data.get(key)
    #         if value is not None:
    #             setattr(debtor, key, value)

    #     # 2. Регион рождения
    #     birth_mode = data.get("birth_region_mode")

    #     if birth_mode == "existing":
    #         debtor.birth_region_id = data.get("birth_region_id")

    #     elif birth_mode == "new":
    #         city = data.get("new_birth_region_city")
    #         region_name = data.get("new_birth_region_name")
    #         if city:
    #             region = await self.region_service.get_or_create_region(
    #                 city=city,
    #                 region_name=region_name,
    #             )
    #             debtor.birth_region_id = region.id

    #     # 3. Адрес прописки
    #     ra_mode = data.get("residential_address_mode")

    #     if ra_mode == "existing":
    #         new_id = data.get("residential_address_id")
    #         if new_id is not None:
    #             # Если поле выбрано как пустое, то в бд ничего не меняем
    #             # Присваиваем только не пустые значения
    #             debtor.residential_address_id = new_id

    #     elif ra_mode == "new":
    #         # Получаем данные из формы
    #         street = data.get("new_ra_street")
    #         house = data.get("new_ra_house")
    #         city = data.get("new_ra_city")
    #         flat=int(data.get("new_ra_flat")) if data.get("new_ra_flat") else None

    #         if street and house and city:
    #             region = await self.region_service.get_or_create_region(
    #                 city=city,
    #                 region_name=data.get("new_ra_region_name"),
    #             )
    #             address = await self.address_service.create_address(
    #                 street=street,
    #                 house=house,
    #                 building=data.get("new_ra_building"),
    #             )
    #             ra = await self.residential_service.create_address(
    #                 region_id=region.id if region else None,
    #                 address_id=address.id,
    #                 flat=flat
    #             )
    #             debtor.residential_address_id = ra.id

    #     accounts_data = data.get("accounts") or []

    #     await self.account_service.sync_accounts(
    #         debtor_id=debtor.id,
    #         accounts_data=accounts_data,
    #     )

    #     # 4. Сохранение
    #     return await self.repository.update_debtor(debtor)

    # async def delete_debtor(self, user_id: int, debtor_id: int):
    #     return await self.repository.delete_debtor(user_id, debtor_id)
    

