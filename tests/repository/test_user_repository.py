import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from shared.config.db.models import User
from shared.config.schemas.user_schemas import UserUpdateSchema
from shared.core.repository.user_repository import UserAlchemyRepository


@pytest.mark.asyncio
async def test_create_default_roles_and_assign(session: AsyncSession):
    repo = UserAlchemyRepository(session)

    await repo.create_default_roles()
    await session.commit()

    admin = await repo.get_role_by_name("admin")
    user_role = await repo.get_role_by_name("user")
    assert admin is not None
    assert user_role is not None

    # повторный вызов идемпотентен
    await repo.create_default_roles()
    await session.commit()

    user = User(
        username="new_user",
        email="new@example.com",
        hashed_password="hash",
    )
    created = await repo.create_user(user)
    assert created is not None
    assert created.id is not None

    assigned = await repo.assign_role(created.id, user_role.id)
    assert assigned.user_id == created.id
    assert assigned.role_id == user_role.id

    # повторное назначение возвращает ту же роль
    again = await repo.assign_role(created.id, admin.id)
    assert again.id == assigned.id


@pytest.mark.asyncio
async def test_get_user_by_email_and_id(session: AsyncSession, user: User):
    repo = UserAlchemyRepository(session)

    by_email = await repo.get_user(email=user.email)
    assert by_email is not None
    assert by_email.id == user.id

    by_id = await repo.get_user(id=user.id)
    assert by_id is not None
    assert by_id.email == user.email


@pytest.mark.asyncio
async def test_get_user_with_profile(session: AsyncSession, user: User):
    repo = UserAlchemyRepository(session)

    profile = await repo.get_user_with_profile(user.id)
    assert profile is not None
    assert profile.id == user.id


@pytest.mark.asyncio
async def test_update_user(session: AsyncSession, user: User):
    repo = UserAlchemyRepository(session)
    data = UserUpdateSchema(username="updated_name")

    updated = await repo.update_user(user, data)

    assert updated is not None
    assert updated.username == "updated_name"


@pytest.mark.asyncio
async def test_get_user_role(session: AsyncSession, user: User):
    repo = UserAlchemyRepository(session)
    await repo.create_default_roles()
    role = await repo.get_role_by_name("user")

    assigned = await repo.assign_role(user.id, role.id)
    await session.commit()

    found = await repo.get_user_role(user.id)
    assert found is not None
    assert found.id == assigned.id
    assert found.role_id == role.id
