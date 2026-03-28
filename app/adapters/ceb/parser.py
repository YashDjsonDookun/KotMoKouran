from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Optional
from zoneinfo import ZoneInfo

from selectolax.parser import HTMLParser

from app.core.logging import get_logger
from app.models.outage import OutageCandidate

logger = get_logger("ceb.parser")

MU_TZ = ZoneInfo("Indian/Mauritius")

FRENCH_MONTHS = {
    "janvier": 1, "février": 2, "fevrier": 2, "mars": 3,
    "avril": 4, "mai": 5, "juin": 6, "juillet": 7,
    "août": 8, "aout": 8, "septembre": 9, "octobre": 10,
    "novembre": 11, "décembre": 12, "decembre": 12,
}

FRENCH_DATE_RE = re.compile(
    r"Le\s+\w+\s+(\d{1,2})\s+(\w+)\s+(\d{4})\s+de\s+(\d{2}:\d{2}:\d{2})\s+[àa]\s+(\d{2}:\d{2}:\d{2})",
    re.IGNORECASE,
)

JS_VAR_RE = re.compile(
    r"var\s+arDistrictLocations\s*=\s*(\{.*?\})\s*;",
    re.DOTALL,
)


def extract_district_data(html: str) -> dict[str, str]:
    """Extract the arDistrictLocations JS variable from the HTML."""
    match = JS_VAR_RE.search(html)
    if not match:
        logger.error("js_var_not_found", pattern="arDistrictLocations")
        return {}

    raw_json = match.group(1)
    try:
        data = json.loads(raw_json)
    except json.JSONDecodeError:
        raw_json = raw_json.replace("\\/", "/")
        try:
            data = json.loads(raw_json)
        except json.JSONDecodeError as e:
            logger.error("json_decode_failed", error=str(e))
            return {}

    logger.info("districts_extracted", count=len(data))
    return data


def parse_district_table(district_key: str, html_fragment: str) -> list[OutageCandidate]:
    """Parse the HTML table fragment for a single district."""
    candidates: list[OutageCandidate] = []
    tree = HTMLParser(html_fragment)

    rows = tree.css("tr")
    for row in rows:
        cells = row.css("td")
        if len(cells) < 3:
            continue

        date_raw = cells[0].text(strip=True)
        locality = cells[1].text(strip=True)
        streets = cells[2].text(strip=True)

        if not date_raw and not locality and not streets:
            continue

        start_time, end_time = parse_french_date(date_raw)

        candidates.append(
            OutageCandidate(
                district_key=district_key,
                locality=locality,
                street_text_raw=streets,
                date_raw=date_raw,
                start_time=start_time,
                end_time_expected=end_time,
            )
        )

    return candidates


def parse_french_date(text: str) -> tuple[Optional[datetime], Optional[datetime]]:
    """Parse French date like 'Le samedi 28 mars 2026 de 08:30:00 à 15:00:00'."""
    if not text:
        return None, None

    match = FRENCH_DATE_RE.search(text)
    if not match:
        logger.debug("date_parse_failed", text=text[:80])
        return None, None

    day = int(match.group(1))
    month_name = match.group(2).lower()
    year = int(match.group(3))
    start_str = match.group(4)
    end_str = match.group(5)

    month = FRENCH_MONTHS.get(month_name)
    if month is None:
        logger.warning("unknown_french_month", month=month_name)
        return None, None

    try:
        sh, sm, ss = (int(x) for x in start_str.split(":"))
        eh, em, es = (int(x) for x in end_str.split(":"))
        start_dt = datetime(year, month, day, sh, sm, ss, tzinfo=MU_TZ)
        end_dt = datetime(year, month, day, eh, em, es, tzinfo=MU_TZ)
        return start_dt, end_dt
    except (ValueError, OverflowError) as e:
        logger.warning("date_construction_failed", error=str(e))
        return None, None


def parse_ceb_html(html: str) -> list[OutageCandidate]:
    """Full parse pipeline: extract JS var, parse all districts."""
    district_data = extract_district_data(html)
    all_candidates: list[OutageCandidate] = []

    for district_key, html_fragment in district_data.items():
        candidates = parse_district_table(district_key, html_fragment)
        for c in candidates:
            c.district_key = district_key
        all_candidates.extend(candidates)
        logger.info(
            "district_parsed",
            district=district_key,
            candidate_count=len(candidates),
        )

    logger.info("total_candidates_parsed", total=len(all_candidates))
    return all_candidates
