import logging

import httpx
from bs4 import Tag, BeautifulSoup

from normalization import normalize_job

logger = logging.getLogger(__name__)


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
    "work_mode",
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
        "title": text_or_none(offer.select_one("h2.job-item__position")),
        "company": text_or_none(offer.select_one("span.small.text-gray-800")),
        "location": text_or_none(offer.select_one("span.location-text")),
        "description": text_or_none(offer.select_one("span.js-original-text")),
        "reference": reference,
        "meta_items": meta_items,
        "salary_indicator": text_or_none(
            offer.select_one("span.text-body-tertiary.fw-medium")
        ),
    }


async def get_total_pages(client: httpx.AsyncClient, url: str):
    response = await client.get(url, params={"page": 1})

    soup = BeautifulSoup(response.content, "html.parser")
    pagination = soup.select("ul.pagination_with_numbers li.page-item .page-link")

    total_pages = [
        int(page_item.get_text())
        for page_item in pagination
        if page_item.get_text().isdigit()
    ]

    return max(total_pages) if total_pages else 1


async def get_djinni_job(page, client: httpx.AsyncClient, url: str):
    response = await client.get(url, params={"page": page})

    logger.info("Get djinni job from page=%s", page)
    soup = BeautifulSoup(response.content, "html.parser")

    return [
        normalize_job(parse_job_card(job))
        for job in soup.find_all(
            "div", class_="job-item card-link fs-5 mb-4 rounded-2 p-2"
        )
    ]
