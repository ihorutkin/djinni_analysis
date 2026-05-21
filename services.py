import logging

import asyncio
import time
from asyncio import Semaphore

import httpx

from sqlalchemy.ext.asyncio import AsyncSession

from crud import save_to_db, clear_jobs
from scraper import get_djinni_job, URL, get_total_pages

logger = logging.getLogger(__name__)


async def fetch(page: int, client: httpx.AsyncClient, sem: Semaphore):
    async with sem:
        return await get_djinni_job(page=page, client=client, url=URL)


async def main(start_page: int, stop_page: int):
    async with httpx.AsyncClient() as client:
        async with asyncio.TaskGroup() as tg:
            tasks = [
                tg.create_task(get_djinni_job(page, client, URL))
                for page in range(start_page, stop_page)
            ]

    all_jobs = [job for task in tasks for job in task.result()]
    print("All offers: ", all_jobs)


async def scrape_and_save(session: AsyncSession):
    sem = asyncio.Semaphore(10)

    logger.info("Scrape started")
    async with httpx.AsyncClient() as client:
        total_pages = await get_total_pages(client=client, url=URL)

        async with asyncio.TaskGroup() as tg:
            tasks = [
                tg.create_task(fetch(page=page, client=client, sem=sem))
                for page in range(1, total_pages + 1)
            ]

    all_jobs = [job for task in tasks for job in task.result()]

    saved, skipped = await save_to_db(session=session, jobs=all_jobs)
    logger.info("Scrape finished")

    return {"saved": saved, "skipped": skipped}


if __name__ == "__main__":
    start = time.perf_counter()
    asyncio.run(main(1, 10))
    # asyncio.run(clear_jobs())
    duration = time.perf_counter() - start

    print(f"Duration: {duration}")
