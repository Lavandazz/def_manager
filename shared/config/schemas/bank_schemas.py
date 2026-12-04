from shared.config.schemas.address_schemas import MailAddress
from shared.config.schemas.base import BaseSchema, ORMSchema


class AccountCreate(BaseSchema):
    number: str

class AccountSchema(AccountCreate, ORMSchema):
    id: int
    

class BaseBankSchema(BaseSchema):
    name: str
    mail_address: MailAddress
    accounts: AccountSchema


class BankSchema(BaseBankSchema):
    id: int


