from sqlalchemy import delete, select, update
from sqlalchemy.orm import joinedload

from shared.config.db.abstract_repository import AbstractUserRepository
from shared.config.db.models import Case, MailAddress, Role, User, UserRole
from shared.config.logger_config import db_logger


class UserAlchemyRepository(AbstractUserRepository):
    """
    Класс для работы с базой данных через SQLAlchemy.
    """

    def __init__(self, session):
        self.session = session

    async def create_default_roles(self) -> None:
        """Создание прав пользователя"""
        for role_name in ("admin", "user"):
            if await self.get_role_by_name(role_name) is None:
                self.session.add(Role(role=role_name))
        await self.session.flush()

    async def get_role_by_name(self, role_name: str) -> Role | None:
        """Получение роли"""
        result = await self.session.execute(select(Role).where(Role.role == role_name))
        return result.scalar_one_or_none()

    async def get_user_role(self, user_id: int) -> UserRole | None:
        result = await self.session.execute(
            select(UserRole).where(UserRole.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def assign_role(self, user_id: int, role_id: int) -> UserRole:
        """Идемпотентно: если у пользователя уже есть роль — возвращаем её."""
        existing = await self.get_user_role(user_id)
        if existing is not None:
            return existing
        user_role = UserRole(user_id=user_id, role_id=role_id)
        self.session.add(user_role)
        await self.session.flush()
        return user_role

    async def create_user(self, user: User):
        try:
            self.session.add(user)
            # await self.session.commit()
            await (
                self.session.flush()
            )  # чтобы до коммита успеть привязать роль к пользователю
            # flush отправляет INSERT в БД (и выдаёт id), но не фиксирует
            db_logger.info(f"Сохранен новый пользователь {user.username}")
            await self.session.refresh(user)  #  id появится после refresh
            return (
                user  # возвращаем объект user, чтобы использовать его данные в ответе
            )

        except Exception as e:
            await self.session.rollback()
            db_logger.exception(f"не удалось сохранить токен в бд: {e}")

    async def get_user(self, telegram_id=None, email=None, id=None) -> User | None:
        """
        Получение пользователя по полю email.
        email=None для того, что в первом входе в базе нет данных об email (для теста базы)
        """
        try:
            if telegram_id:
                result = await self.session.execute(
                    select(User).where(User.telegram_id == telegram_id)
                )
                user = result.scalar_one_or_none()
                db_logger.debug(f"Пользователь по Telegram ID: {email}")
                return user

            elif email:
                db_logger.debug(f"Поиск пользователя по Email: {email}")
                result = await self.session.execute(
                    select(User).where(User.email == email)
                )
                user = result.scalar_one_or_none()
                db_logger.debug(f"Пользователь по Email: {user}")
                return user

            else:
                db_logger.debug(f"Поиск пользователя по ID: {id}")
                result = await self.session.execute(select(User).where(User.id == id))
                user = result.scalar_one_or_none()
                db_logger.debug(f"Пользователь по ID: {id}, {user}")
                return user

        except Exception as e:
            db_logger.exception(f"Ошибка при получении пользователя: {e}")
            return None

    async def get_user_with_profile(self, user_id: int) -> User | None:
        """
        Полный запрос для отображения профиля: подгружает sro, mail_address
        """
        stmt = (
            select(User)
            .where(User.id == user_id)
            .options(
                joinedload(User.sro),
                joinedload(User.mail_address).joinedload(MailAddress.region),
                joinedload(User.mail_address).joinedload(MailAddress.address),
            )
        )
        result = await self.session.execute(stmt)
        user = result.scalar_one_or_none()
        db_logger.debug(f"get_user_with_profile :{user}")
        return user

    async def update_user(self, user: User, user_data):
        try:
            db_logger.debug(f"Данные для обновления пользователя: {user_data}")
            # exclude_unset=True - исключаем поля, которые не были переданы в запросе, чтобы не перезаписывать их значениями по умолчанию

            update_values = user_data.model_dump(exclude_unset=True)
            if not update_values:
                return user

            db_logger.debug("Обновляю поля: %s", update_values)
            stmt = update(User).where(User.id == user.id).values(**update_values)

            await self.session.execute(stmt)
            await self.session.commit()
            await self.session.refresh(
                user
            )  # обновляем объект user после коммита, чтобы получить актуальные данные из БД
            db_logger.info(f"Пользователь обновлен: {user}")

            return user  # возвращаем обновленного пользователя, чтобы использовать его данные в ответе

        except Exception:
            await self.session.rollback()
            db_logger.exception("Ошибка при обновлении пользователя: {e}")

    async def delete_user(self, user: User) -> bool:
        try:
            await self.session.execute(
                delete(UserRole).where(UserRole.user_id == user.id)
            )
            await self.session.execute(
                update(Case).where(Case.id_user == user.id).values(id_user=None)
            )
            await self.session.delete(user)
            await self.session.commit()
            return True
        except Exception as e:
            await self.session.rollback()
            db_logger.exception("Ошибка при удалении пользователя: %s", e)
            return False
