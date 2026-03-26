
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.infrastructure.auth.password_hasher import Argon2PasswordHasher
from src.infrastructure.config.settings import Settings
from src.infrastructure.persistence.postgres.models.user import UserModel
from src.infrastructure.persistence.postgres.models.user_role import UserRoleModel


async def ensure_admin(sessionmaker: async_sessionmaker[AsyncSession], settings: Settings) -> None:
    if not (settings.ADMIN_USERNAME and settings.ADMIN_EMAIL and settings.ADMIN_PASSWORD):
        return

    async with sessionmaker() as session:
        stmt = select(UserModel).where(UserModel.username == settings.ADMIN_USERNAME)
        result = await session.execute(stmt)
        if result.scalar_one_or_none() is not None:
            return

        hashed = Argon2PasswordHasher().hash(settings.ADMIN_PASSWORD)
        user = UserModel(
            username=settings.ADMIN_USERNAME,
            email=settings.ADMIN_EMAIL,
            full_name="Admin",
            password_hash=hashed.value,
            is_active=True,
        )
        session.add(user)
        await session.flush()

        for role in ("admin", "experimenter", "approver"):
            session.add(UserRoleModel(user_id=user.id, role=role))

        await session.commit()
