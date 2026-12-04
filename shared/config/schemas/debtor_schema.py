from datetime import date, datetime

from pydantic import field_validator, model_validator
from shared.config.db.models import DebtorType
from shared.config.schemas.address_schemas import RegionSchema, ResidentialAddress, ParsedAddress
from shared.config.schemas.bank_schemas import AccountSchema
from shared.config.schemas.base import BaseSchema


class BaseDebtor(BaseSchema):
    """Схема используется для валидации входных данных из парсера"""
    # debtor_type: DebtorType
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

    @field_validator("birthday", mode="before")
    @classmethod
    def parse_birthday(cls, v):
        """Валидация даты рождения из строки в datetime"""
        if v is None or v == "":
            return None
        if isinstance(v, str):
            v = v.strip()
            # формат парсера: "16.09.1986 0:00:00"
            for fmt in ("%d.%m.%Y %H:%M:%S", "%d.%m.%Y", "%Y-%m-%d"):
                try:
                    return datetime.strptime(v, fmt).date()
                except ValueError:
                    continue
        raise ValueError(f"Не удалось разобрать дату рождения: {v!r}")