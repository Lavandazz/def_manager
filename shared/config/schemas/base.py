from pydantic import BaseModel, ConfigDict


class BaseSchema(BaseModel):
    """Общая база: тримим строки у всех наследников."""

    model_config = ConfigDict(
        str_strip_whitespace=True
    )  # все str-поля автоматически strip


class ORMSchema(BaseSchema):
    """База для output-схем: читаем из SQLAlchemy-объектов."""

    model_config = ConfigDict(
        from_attributes=True, str_strip_whitespace=True
    )  # можно создавать модель из ORM-объекта (не только из dict)
