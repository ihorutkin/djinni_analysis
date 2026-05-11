from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from services import scrape_and_save

router = APIRouter()


@router.get("/")
async def root():
    return {"message": "Hello Djinni Scrapper"}


@router.post("/scrape")
async def scrape(
    start: int = 1, stop: int = 10, session: AsyncSession = Depends(get_db)
):
    count = await scrape_and_save(session=session, start_page=start, stop_page=stop)
    return count
