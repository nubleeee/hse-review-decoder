from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from review_decoder.database import Base


class BaseRepository[T: Base]:
    def __init__(self, model: type[T], session: AsyncSession) -> None:
        self.model = model
        self.session = session

    async def add(self, entity: T) -> None:
        self.session.add(entity)
        await self.session.flush()

    async def delete_all(self) -> None:
        await self.session.execute(delete(self.model))
