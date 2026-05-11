from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from database import SessionLocal
from models import Job
from schemas import JobBaseSchema


async def save_to_bd(session: AsyncSession, jobs: list[JobBaseSchema]) -> tuple:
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

    await session.commit()

    return len(offers), skipped


async def clear_jobs():
    async with SessionLocal() as session:
        await session.execute(delete(Job))
        await session.commit()
