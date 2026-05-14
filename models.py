from decimal import Decimal

from sqlalchemy import Integer, String, Numeric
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
