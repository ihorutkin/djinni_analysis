import asyncio
import time

import httpx

from bs4 import BeautifulSoup, Tag
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from database import SessionLocal
from models import Job
from normalization import normalize_job
from schemas import JobBaseSchema

URL = "https://djinni.co/jobs/"


OFFER_FIELDS = [
    "title",
    "company",
    "requirement_exp",
    "requirements",
    "description",
    "min_salary",
    "max_salary",
    "location",
    "reference_to_djinni",
    "job_type",
]


def text_or_none(tag: Tag):
    return tag.get_text(strip=True) if tag else None


def parse_job_card(offer: Tag) -> dict:
    meta_block = offer.select_one("div.fw-medium.d-flex.flex-wrap.align-items-center")
    meta_items = (
        [s.get_text(strip=True) for s in meta_block.select("span.text-nowrap")]
        if meta_block
        else []
    )

    reference_tag = offer.select_one("a.job_item__header-link")
    reference = "https://djinni.co" + reference_tag["href"] if reference_tag else None

    return {
        "title": text_or_none(offer.select_one("h2.job-item__position")),  # ще не текст
        "company": text_or_none(offer.select_one("span.small.text-gray-800")),
        "location": text_or_none(offer.select_one("span.location-text")),
        "description": text_or_none(offer.select_one("span.js-original-text")),
        "reference": reference,
        "meta_items": meta_items,
        "salary_indicator": text_or_none(
            offer.select_one("span.text-body-tertiary.fw-medium")
        ),
    }


async def get_djinni_job(page, client: httpx.AsyncClient, url: str):
    response = await client.get(url, params={"page": page})

    soup = BeautifulSoup(response.content, "html.parser")

    return [
        normalize_job(parse_job_card(job))
        for job in soup.find_all(
            "div", class_="job-item card-link fs-5 mb-4 rounded-2 p-2"
        )
    ]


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


async def main(start_page: int, stop_page: int):
    async with httpx.AsyncClient() as client:
        async with asyncio.TaskGroup() as tg:
            tasks = [
                tg.create_task(get_djinni_job(page, client, URL))
                for page in range(start_page, stop_page)
            ]

    all_jobs = [job for task in tasks for job in task.result()]
    print("All offers: ", all_jobs)


async def scrape_and_save(session: AsyncSession, start_page: int, stop_page: int):
    async with httpx.AsyncClient() as client:
        async with asyncio.TaskGroup() as tg:
            tasks = [
                tg.create_task(get_djinni_job(page=page, client=client, url=URL))
                for page in range(start_page, stop_page)
            ]

    all_jobs = [job for task in tasks for job in task.result()]

    saved, skipped = await save_to_bd(session=session, jobs=all_jobs)

    return {"saved": saved, "skipped": skipped}


async def clear_jobs():
    async with SessionLocal() as session:
        await session.execute(delete(Job))
        await session.commit()


if __name__ == "__main__":
    start = time.perf_counter()
    asyncio.run(main(1, 10))
    # asyncio.run(clear_jobs())
    duration = time.perf_counter() - start

    print(f"Duration: {duration}")
