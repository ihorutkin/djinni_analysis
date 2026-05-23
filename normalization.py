import re
import textwrap

from models import Job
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


def extract_category(items: list[str]) -> str | None:
    for item in items:
        if not EXPERIENCE_RE.search(item) and not LANGUAGE_RE.search(item):
            return item

    return None


def format_job(job: Job):
    job_title = job.title
    job_company = job.company
    requirement_exp = job.requirement_exp
    requirements = job.requirements
    min_salary = job.min_salary
    max_salary = job.max_salary
    location = job.location
    work_mode = job.work_mode
    reference_to_djinni = job.reference_to_djinni

    salary = (
        f"${min_salary} - ${max_salary}"
        if min_salary and max_salary
        else "Not specified"
    )

    requirements_text = requirements or "Not specified"

    return textwrap.dedent(f"""
    <b>🚀 {job_title}</b>

    🏢 <b>Company:</b> {job_company}
    📍 <b>Location:</b> {location}
    🏠 <b>Work Mode:</b> {work_mode}
    💼 <b>Experience:</b> {requirement_exp}
    💰 <b>Salary:</b> {salary}

    🛠 <b>Requirements:</b>
    {requirements_text}

    🔗 <a href="{reference_to_djinni}">View Job</a>
    """)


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
        work_mode=extract_category(raw["meta_items"]),
        min_salary=None,
        max_salary=None,
    )
