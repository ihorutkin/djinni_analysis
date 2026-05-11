import asyncio
import time

import httpx

from sqlalchemy.ext.asyncio import AsyncSession

from crud import save_to_bd
from scraper import get_djinni_job

URL = "https://djinni.co/jobs/"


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


if __name__ == "__main__":
    start = time.perf_counter()
    asyncio.run(main(1, 10))
    # asyncio.run(clear_jobs())
    duration = time.perf_counter() - start

    print(f"Duration: {duration}")
