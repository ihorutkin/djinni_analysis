import logging

from decimal import Decimal
from math import ceil

from pydantic import BaseModel
from sqlalchemy import select, delete, func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from database import SessionLocal
from models import Job, Subscription, SentNotification
from schemas import JobBaseSchema, JobReadSchema
from fastapi import HTTPException, Request, status

logger = logging.getLogger(__name__)


class JobFilter(BaseModel):
    company: str | None = None
    location: str | None = None
    min_salary: Decimal | None = None
    max_salary: Decimal | None = None
    work_mode: str | None = None


async def get_subscription_by_chat_id(
    session: AsyncSession, chat_id: int
) -> Subscription | None:
    result = await session.execute(
        select(Subscription).where(Subscription.chat_id == chat_id)
    )
    subscription = result.scalar_one_or_none()

    return subscription


async def save_to_db(session: AsyncSession, jobs: list[JobBaseSchema]) -> tuple:
    offers = []
    skipped = 0
    for job in jobs:
        exs_job = await session.scalar(
            select(Job).where(Job.reference_to_djinni == job.reference_to_djinni)
        )

        if exs_job is not None:
            skipped += 1
            continue

        new_job = Job(**job.model_dump())
        offers.append(new_job)

    session.add_all(offers)

    try:
        await session.commit()
    except IntegrityError as e:
        logger.exception(f"Unique constraint fail with error message: {e}")
        await session.rollback()

    return len(offers), skipped


async def clear_jobs():
    async with SessionLocal() as session:
        await session.execute(delete(Job))
        await session.commit()


async def get_job_by_id(session: AsyncSession, job_id: int) -> JobReadSchema:
    result = await session.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()

    if job:
        return job

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"There is no job with such {job_id}",
    )


async def filter_jobs(
    request: Request,
    session: AsyncSession,
    filters: JobFilter,
    page: int,
    per_page: int,
) -> dict:
    query = select(Job)

    if filters.company:
        query = query.where(Job.company == filters.company)

    if filters.location:
        query = query.where(Job.location == filters.location)

    if filters.min_salary is not None:
        query = query.where(Job.min_salary >= filters.min_salary)

    if filters.max_salary is not None:
        query = query.where(Job.max_salary <= filters.max_salary)

    if filters.work_mode:
        query = query.where(Job.work_mode == filters.work_mode)

    total_items = await session.scalar(
        select(func.count()).select_from(query.subquery())
    )

    total_pages = max(1, ceil(total_items / per_page))

    if page > total_pages:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="There is not offers that match filters",
        )

    result = await session.execute(
        query.order_by(Job.id).offset((page - 1) * per_page).limit(per_page)
    )

    current_url = request.url

    prev_page = (
        str(current_url.include_query_params(page=page - 1, per_page=per_page))
        if page > 1
        else None
    )
    next_page = (
        str(current_url.include_query_params(page=page + 1, per_page=per_page))
        if page < total_pages
        else None
    )

    jobs = result.scalars().all()

    return {
        "jobs": jobs,
        "page": page,
        "per_page": per_page,
        "prev_page": prev_page,
        "next_page": next_page,
        "total_pages": total_pages,
        "total_items": total_items,
    }


async def upsert_subscription(
    session: AsyncSession, chat_id: int, keywords: list[str]
) -> tuple[Subscription, bool]:
    subscription = await get_subscription_by_chat_id(session=session, chat_id=chat_id)

    keywords_str = ",".join(keywords)

    if subscription:
        subscription.keywords = keywords_str
        result = subscription
        created = False

    else:
        result = Subscription(chat_id=chat_id, keywords=keywords_str)
        session.add(result)
        created = True

    try:
        await session.commit()
        action = "created" if created else "updated"
        logger.info("Subscription %s for chat_id=%s", action, chat_id)
    except IntegrityError as e:
        await session.rollback()
        raise ValueError("Subscription data violates database constraints") from e

    return result, created


async def get_sent_job_ids(session: AsyncSession, subscription_id: int) -> set[int]:
    result = await session.execute(
        select(SentNotification.job_id).where(
            SentNotification.subscription_id == subscription_id
        )
    )

    job_ids = result.scalars().all()

    return set(job_ids)


async def get_all_subscriptions(session: AsyncSession):
    result = await session.execute(select(Subscription))
    subscriptions = result.scalars().all()

    return subscriptions


async def find_matching_jobs(
    session: AsyncSession,
    keywords: list[str],
    exclude_job_ids: set[int] | None = None,
    limit: int = 5,
) -> list[Job]:
    query = select(Job)

    conditions = []

    for kw in keywords:
        like = f"%{kw}%"
        conditions.append(func.lower(Job.title).like(like))
        conditions.append(func.lower(Job.description).like(like))

    query = query.where(or_(*conditions))

    if exclude_job_ids:
        query = query.where(~Job.id.in_(exclude_job_ids))

    query = query.order_by(Job.id.desc()).limit(limit)
    result = await session.execute(query)
    return list(result.scalars().all())
