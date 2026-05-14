from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from crud import get_job_by_id, JobFilter, filter_jobs
from database import get_db
from schemas import JobReadSchema, PaginatedJobSchema
from services import scrape_and_save

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("/scrape")
async def scrape(
    start: int = 1, stop: int = 10, session: AsyncSession = Depends(get_db)
):
    count = await scrape_and_save(session=session, start_page=start, stop_page=stop)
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
