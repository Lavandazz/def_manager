from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException

from shared.core.services.account_service import AccountService
from shared.core.services.auth_service import AuthService
from shared.core.services.bank_service import BankService
from shared.core.services.case_service import CaseService
from shared.core.services.redis_service import RedisService
from shared.core.services.user_service import UserService
from shared.utils.exceptions import VerificationCodeAlreadySent


@pytest.mark.asyncio
async def test_redis_verification_code_lifecycle():
    redis = MagicMock()
    redis.exists = AsyncMock(return_value=0)
    redis.hset = AsyncMock()
    redis.expire = AsyncMock()
    redis.set = AsyncMock()
    redis.hgetall = AsyncMock(return_value={"code": "123456", "username": "test"})
    redis.delete = AsyncMock()
    service = RedisService(redis)

    code = await service.generate_and_save_verification_code(
        "test@example.com", {"username": "test"}
    )

    assert len(code) == 6
    redis.hset.assert_awaited_once()
    redis.expire.assert_awaited_once()
    redis.set.assert_awaited_once()
    assert await service.get_verification_data("test@example.com") == {
        "code": "123456",
        "username": "test",
    }
    await service.delete_verification_code("test@example.com")
    redis.delete.assert_awaited_once_with("verify:test@example.com")


@pytest.mark.asyncio
async def test_redis_verification_code_cooldown():
    redis = MagicMock()
    redis.exists = AsyncMock(return_value=1)
    redis.ttl = AsyncMock(return_value=42)
    service = RedisService(redis)

    with pytest.raises(VerificationCodeAlreadySent, match="42"):
        await service.generate_and_save_verification_code("test@example.com", {})


@pytest.mark.asyncio
async def test_auth_service_blacklisted_and_missing_user():
    token_service = MagicMock()
    token_service.is_token_black = AsyncMock(return_value=True)
    auth_tokens = MagicMock()
    user_service = MagicMock()
    service = AuthService(token_service, auth_tokens, user_service)

    with pytest.raises(HTTPException) as exc:
        await service.get_current_user("black")
    assert exc.value.status_code == 401


@pytest.mark.asyncio
async def test_auth_service_returns_user():
    token_service = MagicMock()
    token_service.is_token_black = AsyncMock(return_value=False)
    auth_tokens = MagicMock()
    auth_tokens.verify_token = AsyncMock(return_value={"id": 7})
    user_service = MagicMock()
    user = SimpleNamespace(id=7)
    user_service.get_user_by_id = AsyncMock(return_value=user)
    service = AuthService(token_service, auth_tokens, user_service)

    assert await service.get_current_user("valid") is user


@pytest.mark.asyncio
async def test_user_service_get_and_role_assignment():
    repository = MagicMock()
    repository.get_user = AsyncMock(return_value=None)
    repository.get_role_by_name = AsyncMock(return_value=SimpleNamespace(id=3))
    repository.assign_role = AsyncMock()
    service = UserService(repository)

    assert await service.get_user(email="missing@example.com") is None
    await service.assign_role(SimpleNamespace(id=9), "user")
    repository.assign_role.assert_awaited_once_with(9, 3)


@pytest.mark.asyncio
async def test_user_service_password_change():
    repository = MagicMock()
    repository.update_user = AsyncMock(return_value=SimpleNamespace(id=1))
    service = UserService(repository)
    user = SimpleNamespace(id=1, hashed_password="old-hash")

    with (
        patch(
            "shared.core.services.user_service.PasswordHasher.verify_password",
            return_value=True,
        ),
        patch(
            "shared.core.services.user_service.PasswordHasher.hash_password",
            return_value="new-hash",
        ),
    ):
        assert await service.change_password(user, "old", "new") is True

    repository.update_user.assert_awaited_once()


@pytest.mark.asyncio
async def test_case_service_delete_checks_owner():
    repository = MagicMock()
    repository.get_case = AsyncMock(return_value=SimpleNamespace(id=1, id_user=5))
    repository.delete_case = AsyncMock(return_value=True)
    service = CaseService(repository)

    assert await service.delete_case(user_id=5, case_id=1) is True
    repository.delete_case.assert_awaited_once_with(5, 1)


@pytest.mark.asyncio
async def test_bank_service_existing_and_create():
    repo = MagicMock()
    existing = SimpleNamespace(id=11, name="Сбер")
    repo.get_by_name = AsyncMock(return_value=existing)
    mail_service = MagicMock()
    service = BankService(repo, mail_service)

    assert await service.get_or_create_bank(name="Сбер") is existing

    repo.get_by_name = AsyncMock(return_value=None)
    mail = SimpleNamespace(id=12)
    mail_service.create_mail_address = AsyncMock(return_value=mail)
    repo.create_bank = AsyncMock(side_effect=lambda bank: bank)

    created = await service.get_or_create_bank(
        name="Новый банк",
        mail_index=123456,
        city="Москва",
        street="Тверская",
        house="1",
    )
    assert created.name == "Новый банк"


@pytest.mark.asyncio
async def test_account_service_sync_add_and_delete():
    existing = SimpleNamespace(id=1, number="old", bank_id=2)
    repo = MagicMock()
    repo.list_by_debtor = AsyncMock(side_effect=[[existing], []])
    repo.create_account = AsyncMock()
    repo.delete_account = AsyncMock()
    bank_service = MagicMock()
    service = AccountService(repo, bank_service)

    result = await service.sync_accounts(
        debtor_id=10,
        accounts_data=[{"number": "40817810000000000002", "bank_id": 3}],
    )

    repo.create_account.assert_awaited_once()
    repo.delete_account.assert_awaited_once_with(existing)
    assert result == []
