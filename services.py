import logging

import asyncio
from asyncio import Semaphore

import httpx

from sqlalchemy.ext.asyncio import AsyncSession

from bot.bot import bot
from crud import (
    save_to_db,
    clear_jobs,
    get_sent_job_ids,
    find_matching_jobs,
    get_all_subscriptions,
)
from models import Subscription, SentNotification
from normalization import format_job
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


async def scrape_and_save(session: AsyncSession, max_pages: int | None = None):
    sem = asyncio.Semaphore(10)

    logger.info("Scrape started (max_pages=%s)", max_pages)
    async with httpx.AsyncClient() as client:
        total_pages = await get_total_pages(client=client, url=URL)

        if max_pages:
            total_pages = min(total_pages, max_pages)

        async with asyncio.TaskGroup() as tg:
            tasks = [
                tg.create_task(fetch(page=page, client=client, sem=sem))
                for page in range(1, total_pages + 1)
            ]

    all_jobs = [job for task in tasks for job in task.result()]

    saved, skipped = await save_to_db(session=session, jobs=all_jobs)
    logger.info("Scrape finished: saved=%s skipped=%s", saved, skipped)

    return {"saved": saved, "skipped": skipped}


async def notify_subscriber(session: AsyncSession, bot, subscription: Subscription):
    keywords = [kw.strip() for kw in subscription.keywords.split(",") if kw.strip()]
    sent_ids = await get_sent_job_ids(session, subscription.id)
    matches = await find_matching_jobs(
        session=session, keywords=keywords, exclude_job_ids=sent_ids
    )

    for job in matches:
        try:
            await bot.send_message(
                subscription.chat_id,
                format_job(job),
                parse_mode="HTML",
                disable_web_page_preview=True,
            )
        except Exception:
            logger.exception(
                "Failed to send job=%s to chat=%s", job.id, subscription.chat_id
            )

        session.add(SentNotification(subscription_id=subscription.id, job_id=job.id))

    await session.commit()


async def notify_all_subscribers(session: AsyncSession):
    subs = await get_all_subscriptions(session)

    for sub in subs:
        try:
            await notify_subscriber(session=session, bot=bot, subscription=sub)
        except Exception:
            logger.exception("Failed to notify subscription=%s", sub.id)
