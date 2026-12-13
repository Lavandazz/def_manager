from datetime import date

from shared.config.schemas.base import BaseSchema


class CourtSessionSchema(BaseSchema):
    court: str
    date_court: date
    time_court: str
    hall_court: str
