from types import TracebackType
from typing import Self

from sqlalchemy.ext.asyncio import AsyncSession

from review_decoder.repositories.prediction_repository import PredictionRepository


class UnitOfWork:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self.predictions = PredictionRepository(session)

    async def __aenter__(self) -> Self:
        await self._session.begin()
        return self

    async def commit(self) -> None:
        await self._session.commit()

    async def rollback(self) -> None:
        await self._session.rollback()

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        if self._session.in_transaction():
            await self.rollback()
