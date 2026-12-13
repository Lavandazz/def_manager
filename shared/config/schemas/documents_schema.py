from pydantic import BaseModel, ConfigDict


class ParsDocumentSchema(BaseModel):
    id: int
    date: str | None = None
    declarer: str | None = None
    document: str | None = None
    status: str | None = None

    model_config = ConfigDict(from_attributes=True)
