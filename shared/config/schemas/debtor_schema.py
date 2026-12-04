from datetime import date
from shared.config.db.models import DebtorType
from shared.config.schemas.address_schemas import RegionSchema, ResidentialAddress, ParsedAddress
from shared.config.schemas.bank_schemas import AccountSchema
from shared.config.schemas.base import BaseSchema


class BaseDebtor(BaseSchema):
    debtor_type: DebtorType
    name: str
    inn: int | None = None
    snils: int | None = None
    birthday: date | None = None
    birth_region: RegionSchema | None = None
    residential_address: ResidentialAddress | None = None
    

class DebtorSchema(BaseDebtor):
    id: int
    

class DebtorDetailSchema(BaseSchema):
    debtor: DebtorSchema
    accounts: list[AccountSchema]


class DebtorParsedCreate(BaseDebtor):
    """Вход из парсера: ФИО + ИНН + дата рождения + адрес."""
    birth_place: str | None = None
    address: ParsedAddress | None = None