from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, Integer, Float, UniqueConstraint, Index, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class Review(Base):
    __tablename__ = "reviews"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    app_id: Mapped[int] = mapped_column(ForeignKey("apps.id", ondelete="CASCADE"), nullable=False)

    # Anonymous author key.
    author_key: Mapped[str] = mapped_column(String(64), nullable=False)

    rating: Mapped[float] = mapped_column(Float, nullable=False)
    text: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    app = relationship("AppItem", back_populates="reviews")

    __table_args__ = (
        UniqueConstraint("app_id", "author_key", name="uq_review_one_per_author_per_app"),
        Index("ix_reviews_app_id_created_at", "app_id", "created_at"),
    )
