from shared.config.schemas.base import BaseSchema


class BaseRegionSchema(BaseSchema):
    region_name : str | None = None
    city: str


class RegionSchema(BaseRegionSchema):
    id: int


class BaseAddress(BaseSchema):
    street: str
    house: str
    building: str | None = None


class AddressSchema (BaseAddress):
    id: int


class BaseMailAddress(BaseSchema):
    mail_index: int
    region: RegionSchema
    address: AddressSchema

class BaseResidentialAddress(BaseSchema):
    region: RegionSchema
    address: AddressSchema
    flat: int | None = None

class MailAddress(BaseMailAddress):
    id: int


class ResidentialAddress(BaseResidentialAddress):
    id: int


class ParsedAddress(BaseSchema):
    """Схема для валидации данных полученных из парсера перед сохранением в базу"""
    postal: str | None = None
    region_name: str | None = None
    city: str
    street: str | None = None
    house: str | None = None
    building: str | None = None
    flat: int | None = None

