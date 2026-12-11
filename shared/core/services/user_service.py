from shared.utils.exceptions import UserNotFoundError
from shared.config.settings_env import settings
from shared.utils.password_hasher import PasswordHasher
from shared.config.db.models import User
from shared.config.schemas.user_schemas import (
    UserEfrsbSchema,
    UserPasswordSchema,
    UserRegistration,
    UserSroUpdateSchema,
    UserUpdateSchema,
)
from shared.config.logger_config import db_logger


class UserService:

    def __init__(self, repository):
        self.repository = repository

    async def create_user(self, user_data: UserRegistration) -> User | None:
        """
        Регистрация нового пользователя
        """
        new_user = User(
            username=user_data.username,
            email=user_data.email,
            hashed_password=user_data.password,
            telegram_id=user_data.telegram_id,
        )
        user = await self.repository.create_user(new_user)
        await self.assign_role(user, "user")
        return user

    async def init_defaults(self) -> None:
        """инициализация: роли + админ."""
        await self.repository.create_default_roles()

        admin = await self.repository.get_user(email=settings.ADMIN_EMAIL)
        if admin is not None:
            return

        admin = await self.repository.create_user(
            User(
                username="admin",
                email=settings.ADMIN_EMAIL,
                hashed_password=PasswordHasher.hash_password(settings.ADMIN_PASSWORD),
            )
        )
        await self.assign_role(admin, "admin")

    async def assign_role(self, user: User, role_name: str) -> None:
        role = await self.repository.get_role_by_name(role_name)
        if role is None:
            # на случай, если init_defaults ещё не вызывался
            await self.repository.create_default_roles()
            role = await self.repository.get_role_by_name(role_name)
        await self.repository.assign_role(user.id, role.id)

    async def get_user(self, telegram_id=None, email=None) -> User | None:
        """
        Проверяем есть ли юзер в базе по уникальному полю telegram_id, email.
        :param telegram_id: передаем для отладки, тк в базе нет данных по email, но в дальнейшем будет использоваться email для получения юзера
        :param email:
        :return: объект User, если найден, иначе None
        """
        if telegram_id:
            return await self.repository.get_user(telegram_id=int(telegram_id))

        elif email:
            return await self.repository.get_user(email=email)

        else:
            return None

    async def get_user_profile(self, user_id) -> User:
        """
        Получаем юзера по id для получения данных + связные данные СРО, адреса  из БД при отображении профиля
        :return: объект User, если найден, иначе исключение
        """
        user = await self.repository.get_user_with_profile(user_id=user_id)
        if user is None:
            raise UserNotFoundError(user_id)

        return user

    async def get_user_by_id(self, user_id) -> User | None:
        """
        Получаем юзера по id для проверки токена и получения данных юзера из БД при авторизации
        :param user_id: id пользователя, извлекаемый из токена
        :return: объект User, если найден, иначе исключение
        """
        user = await self.repository.get_user(id=user_id)
        if user is None:
            raise UserNotFoundError(user_id)
        return user

    def needs_password_setup(self, user: User) -> bool:
        """
        роверка, сменил ли пользователь стандартный пароль на свой
        True — пользователь ещё не задавал свой пароль.
        """
        return PasswordHasher.compare_password(
            user_hashed_password=user.hashed_password
        )

    async def set_password(self, user: User, new_password: str) -> User | None:
        """
        Добавление пароля
        Метод применяется в измнении пароля
        """
        hashed_password = PasswordHasher.hash_password(new_password)
        return await self.repository.update_user(
            user, UserPasswordSchema(hashed_password=hashed_password)
        )

    async def change_password(
        self, user: User, current_password: str, new_password: str
    ) -> bool:
        """
        Изменение пароля пользователя.
        Если хэши текущего пароля и из бд не совпадают, возвращается False
        :param current_password: текущий пароль
        :param new_password: новый пароль
        :return: bool
        """
        if not PasswordHasher.verify_password(current_password, user.hashed_password):
            return False
        await self.set_password(user, new_password)
        return True

    async def update_user(
        self,
        user: User,
        user_data: UserUpdateSchema | UserEfrsbSchema | UserSroUpdateSchema,
    ):
        """
        Изменение данных пользователей
        """
        db_logger.debug(f"Обновление данных пользователя user_data: {user_data}")
        return await self.repository.update_user(user, user_data)

    async def update_profile(
        self, user: User, profile_data: UserUpdateSchema
    ) -> User | None:
        """
        Обновление профиля: скалярные поля АУ и mail_address_id.
        Вызывать только после успешной проверки пароля в роуте.
        """
        db_logger.debug(f"Обновление профиля user_id={user.id}, data={profile_data}")
        return await self.repository.update_user(user, profile_data)

    async def attach_user_to_sro(self, user_id: int, sro_id: int) -> bool:
        """Связь пользователя и СРО"""
        user = await self.repository.get_user(id=user_id)
        if user is None:
            return False
        return await self.repository.update_user(
            user, UserSroUpdateSchema(sro_id=sro_id)
        )

    async def delete_user(self, email):
        """Удаление пользователя по email."""
        user = await self.repository.get_user(email=email)
        if user is None:
            return False
        return await self.repository.delete_user(user)
