from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from bot.bot import bot
from crud import get_job_by_id, JobFilter, filter_jobs, get_all_subscriptions
from database import get_db
from schemas import JobReadSchema, PaginatedJobSchema
from services import scrape_and_save, notify_subscriber

router = APIRouter(prefix="/jobs", tags=["jobs"])
notification_router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.post("/scrape")
async def scrape(max_pages: int | None = 5, session: AsyncSession = Depends(get_db)):
    count = await scrape_and_save(session=session, max_pages=max_pages)
    return count


@router.get("/", response_model=PaginatedJobSchema)
async def get_filtered_jobs(
    request: Request,
    filters: JobFilter = Depends(),
    page: int = Query(1, ge=1),
    per_page: int = Query(10, ge=1, le=100),
    session: AsyncSession = Depends(get_db),
):
    return await filter_jobs(
        request=request, session=session, filters=filters, page=page, per_page=per_page
    )


@router.get("/{job_id}", response_model=JobReadSchema)
async def get_single_job(job_id: int, session: AsyncSession = Depends(get_db)):
    result = await get_job_by_id(session=session, job_id=job_id)

    return result
