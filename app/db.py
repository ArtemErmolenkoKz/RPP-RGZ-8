import os
from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import URL, CheckConstraint, ForeignKey, create_engine, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
from sqlalchemy.types import DateTime

url = URL.create(
    "postgresql+psycopg",
    username="bank",
    password=os.environ["POSTGRES_PASSWORD"],
    host=os.getenv("DB_HOST", "localhost"),
    database="bank",
)
engine = create_engine(url, pool_pre_ping=True, connect_args={"connect_timeout": 3})
Session = sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class Application(Base):
    __tablename__ = "applications"
    __table_args__ = (
        CheckConstraint("status IN ('submitted','revision','checking','reviewed',"
                        "'ready','opened','rejected','expired','cancelled')"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    number: Mapped[str] = mapped_column(unique=True)
    status: Mapped[str] = mapped_column(index=True, default="submitted")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    company: Mapped[str]
    inn: Mapped[str]
    director: Mapped[str]
    address: Mapped[str]
    currency: Mapped[str]
    documents_complete: Mapped[bool]
    compliance_ok: Mapped[bool | None]
    details_ok: Mapped[bool | None]
    account_number: Mapped[str | None] = mapped_column(unique=True)


class History(Base):
    __tablename__ = "history"

    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[UUID] = mapped_column(ForeignKey("applications.id"), index=True)
    action: Mapped[str]
    from_status: Mapped[str | None]
    to_status: Mapped[str]
    actor_role: Mapped[str]
    actor: Mapped[str]
    comment: Mapped[str]
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.clock_timestamp())
