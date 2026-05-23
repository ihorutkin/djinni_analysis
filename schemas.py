from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class JobBaseSchema(BaseModel):
    title: str
    company: str
    requirement_exp: str | None = None
    requirements: str | None = None
    description: str | None = None
    min_salary: Decimal | None = None
    max_salary: Decimal | None = None
    location: str | None = None
    reference_to_djinni: str
    work_mode: str | None = None


class JobReadSchema(JobBaseSchema):
    id: int

    model_config = ConfigDict(from_attributes=True)


class PaginatedJobSchema(BaseModel):
    jobs: list[JobReadSchema]
    page: int
    per_page: int
    total_pages: int
    total_items: int
    prev_page: str | None
    next_page: str | None
