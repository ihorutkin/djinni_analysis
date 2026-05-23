from datetime import datetime
from decimal import Decimal

from sqlalchemy import Integer, String, Numeric, ForeignKey, BigInteger
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Mapped, mapped_column

Base = declarative_base()


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String, nullable=False)
    company: Mapped[str] = mapped_column(String, nullable=False)
    requirement_exp: Mapped[str | None] = mapped_column(String, nullable=True)
    requirements: Mapped[str | None] = mapped_column(String, nullable=True)
    description: Mapped[str | None] = mapped_column(String, nullable=True)
    min_salary: Mapped[Decimal | None] = mapped_column(
        Numeric, nullable=True, default=None
    )
    max_salary: Mapped[Decimal | None] = mapped_column(
        Numeric, nullable=True, default=None
    )
    location: Mapped[str | None] = mapped_column(String, nullable=True)
    reference_to_djinni: Mapped[str] = mapped_column(
        String, nullable=False, unique=True
    )
    work_mode: Mapped[str] = mapped_column(String, nullable=True)


class Subscription(Base):
    __tablename__ = "subscriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    chat_id: Mapped[int] = mapped_column(BigInteger, unique=True)
    keywords: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)


class SentNotification(Base):
    __tablename__ = "sent_notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    subscription_id: Mapped[int] = mapped_column(ForeignKey("subscriptions.id"))
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id"))
    sent_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
