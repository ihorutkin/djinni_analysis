import asyncio
import logging

from database import SessionLocal
from services import scrape_and_save, notify_all_subscribers

logger = logging.getLogger(__name__)

SCRAPE_INTERVAL = 180
QUICK_SCRAPE_PAGES = 1
FULL_SCRAPE_INTERVAL = 60 * 60 * 24


async def scrape_and_notify_loop():
    while True:
        try:
            async with SessionLocal() as session:
                await scrape_and_save(session=session, max_pages=QUICK_SCRAPE_PAGES)
                await notify_all_subscribers(session=session)
        except asyncio.CancelledError:
            logger.info("Scrape loop cancelled")
            raise
        except Exception:
            logger.exception("Scrape loop iteration failed")
        await asyncio.sleep(SCRAPE_INTERVAL)


async def full_scrape_loop():
    while True:
        await asyncio.sleep(FULL_SCRAPE_INTERVAL)
        try:
            async with SessionLocal() as session:
                await scrape_and_save(session=session)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Full scrape failed")
