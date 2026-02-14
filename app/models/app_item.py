import enum
from sqlalchemy import DateTime, Enum, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import Float

from app.core.db import Base


class AppType(str, enum.Enum):
    miniapp = "miniapp"
    bot = "bot"


class AppItem(Base):
    __tablename__ = "apps"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    type: Mapped[AppType] = mapped_column(Enum(AppType, name="app_type"), index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(200), index=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    url: Mapped[str | None] = mapped_column(String(500), nullable=True)          # для miniapp
    bot_username: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)  # для bots

    added_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    added_by_user = relationship("User")

    created_at = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    category: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    icon_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    rating: Mapped[float | None] = mapped_column(Float, nullable=True)
    reviews = relationship("Review", back_populates="app", cascade="all, delete-orphan")

