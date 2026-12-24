from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from review_decoder.domain.models import Prediction
from review_decoder.repositories.base import BaseRepository


class PredictionRepository(BaseRepository[Prediction]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Prediction, session)

    async def check(self) -> None:
        await self.session.execute(select(Prediction).limit(1))

    async def list_history(
        self, limit: int, offset: int, category: str | None
    ) -> Sequence[Prediction]:
        query = select(Prediction).order_by(Prediction.id.desc())
        if category is not None:
            query = query.where(Prediction.category == category)
        rows = await self.session.scalars(query.limit(limit).offset(offset))
        return rows.all()
