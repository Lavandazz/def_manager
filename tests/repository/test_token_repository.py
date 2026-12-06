import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from shared.core.repository.token_repository import TokenAlchemyRepository


@pytest.mark.asyncio
async def test_add_and_exists_token(session: AsyncSession):
    repo = TokenAlchemyRepository(session)

    assert await repo.exists("abc") is False

    await repo.add_token("abc")

    assert await repo.exists("abc") is True
    assert await repo.exists("other") is False


@pytest.mark.asyncio
async def test_delete_token(session: AsyncSession):
    repo = TokenAlchemyRepository(session)

    await repo.add_token("to-delete")
    assert await repo.delete("to-delete") is True
    assert await repo.exists("to-delete") is False
    assert await repo.delete("missing") is False
