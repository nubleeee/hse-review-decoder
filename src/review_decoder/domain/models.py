from datetime import datetime

from sqlalchemy import DateTime, Float, Index, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from review_decoder.database import Base


class Prediction(Base):
    __tablename__ = "predictions"
    __table_args__ = (Index("ix_predictions_category_id", "category", "id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    title: Mapped[str]
    text: Mapped[str] = mapped_column(Text)
    category: Mapped[str | None]
    prediction: Mapped[int]
    probability: Mapped[float] = mapped_column(Float)
