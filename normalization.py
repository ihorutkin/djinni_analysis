import re
from decimal import Decimal

from schemas import JobBaseSchema

EXPERIENCE_RE = re.compile(r"(\d+)\s+year")
LANGUAGE_RE = re.compile(r"\b(English|Ukrainian|German|Polish|Spanish|French)\b", re.I)
SALARY_RE = re.compile(r"\$\s*(\d+)(?:\s*[-–]\s*(\d+))?")


def extract_experience(items: list[str]) -> str | None:
    for item in items:
        if EXPERIENCE_RE.search(item):
            return item

    return None


def extract_language(items: list[str]) -> str | None:
    for item in items:
        if LANGUAGE_RE.search(item):
            return item

    return None


def extract_category(items: list[str], known: set[str]) -> str | None:
    for item in items:
        if not EXPERIENCE_RE.search(item) and not LANGUAGE_RE.search(item):
            return item

    return None


def clean_text(value: str | None) -> str | None:
    if value is None:
        return None

    cleaned = value.replace("\xa0", " ").strip()
    return cleaned or None


def normalize_job(raw: dict) -> JobBaseSchema:
    return JobBaseSchema(
        title=clean_text(raw["title"]),
        company=clean_text(raw["company"]),
        location=clean_text(raw["location"]),
        description=clean_text(raw["description"]),
        reference_to_djinni=raw["reference"],
        requirement_exp=extract_experience(raw["meta_items"]),
        requirements=extract_language(raw["meta_items"]),
        job_type=extract_category(raw["meta_items"], known=...),
        min_salary=None,
        max_salary=None,
    )
