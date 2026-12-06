"""Фикстуры для unit-тестов репозиториев на in-memory SQLite."""

from datetime import date

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from shared.config.db.models import Base, Case, Debtor, DebtorType, User


@pytest_asyncio.fixture
async def async_engine():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture
async def session(async_engine):
    session_factory = async_sessionmaker(
        async_engine, class_=AsyncSession, expire_on_commit=False
    )
    async with session_factory() as session:
        yield session


@pytest_asyncio.fixture
async def user(session: AsyncSession) -> User:
    user = User(
        username="repo_user",
        email="repo@example.com",
        hashed_password="hash",
        telegram_id=1001,
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


@pytest_asyncio.fixture
async def debtor(session: AsyncSession) -> Debtor:
    debtor = Debtor(
        name="Иванов Иван Иванович",
        debtor_type=DebtorType.PHYSICAL,
        inn=123456789012,
        snils=12345678901,
        birthday=date(1990, 1, 15),
    )
    session.add(debtor)
    await session.commit()
    await session.refresh(debtor)
    return debtor


@pytest_asyncio.fixture
async def case(session: AsyncSession, user: User, debtor: Debtor) -> Case:
    case = Case(
        number_case="A40-12345/2024",
        debtor_name=debtor.name,
        id_user=user.id,
        debtor_id=debtor.id,
        status=0,
        date_case=date(2024, 3, 1),
    )
    session.add(case)
    await session.commit()
    await session.refresh(case)
    return case
