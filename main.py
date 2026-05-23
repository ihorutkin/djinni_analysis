import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from bot.bot import bot, dp
from routes import router, notification_router
from scheduler import scrape_and_notify_loop, full_scrape_loop

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    pooling_task = asyncio.create_task(dp.start_polling(bot))
    scheduler_task = asyncio.create_task(scrape_and_notify_loop())
    full_scrape_task = asyncio.create_task(full_scrape_loop())
    try:
        yield
    finally:
        for task in (pooling_task, scheduler_task, full_scrape_task):
            task.cancel()
        for task in (pooling_task, scheduler_task, full_scrape_task):
            try:
                await task
            except asyncio.CancelledError:
                pass
        await bot.session.close()


app = FastAPI(lifespan=lifespan)

app.include_router(router)
app.include_router(notification_router)


@app.get("/")
async def root():
    return {"message": "Hello Djinni Scrapper"}
