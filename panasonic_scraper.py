"""Panasonic cross-reference scraper using the public result page."""

from typing import Dict, List, Optional
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup, Tag
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


SEARCH_URL = "https://industrial.panasonic.com/ww/cross-search/model"
DEFAULT_TIMEOUT = 30


def _text(element: Optional[Tag]) -> str:
    if not element:
        return ""
    return " ".join(element.get_text(" ", strip=True).split())


def parse_search_html(html: str, part_number: str, source_url: str) -> Dict:
    """Parse the Panasonic cross-reference results table."""
    soup = BeautifulSoup(html, "lxml")
    results: List[Dict[str, str]] = []

    for row in soup.select("#cross-search-model-table tbody tr"):
        cells = row.find_all("td", recursive=False)
        if len(cells) < 4:
            continue

        product_link = cells[0].find("a", href=True)
        data_sheet_link = cells[2].find("a", href=True)

        results.append({
            "panasonic_part_number": _text(product_link or cells[0]),
            "product_name": _text(cells[1].select_one(".tablesaw-cell-content")),
            "product_url": urljoin(SEARCH_URL, product_link["href"]) if product_link else "",
            "catalog_data_sheet_url": (
                urljoin(SEARCH_URL, data_sheet_link["href"])
                if data_sheet_link else ""
            ),
            "comment": _text(cells[3].select_one(".tablesaw-cell-content")),
        })

    return {
        "input_part_number": part_number,
        "no_data": not results,
        "result_count": len(results),
        "results": results,
        "source_url": source_url,
    }


def _new_session() -> requests.Session:
    session = requests.Session()
    retry = Retry(
        total=1,
        connect=1,
        read=1,
        status=1,
        backoff_factor=0.5,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset({"GET"}),
    )
    session.mount("https://", HTTPAdapter(max_retries=retry))
    return session


def _query_with_session(
    session: requests.Session,
    part_number: str,
    timeout: int = DEFAULT_TIMEOUT,
) -> Dict:
    cleaned_part_number = part_number.strip()
    response = session.get(
        SEARCH_URL,
        params={"model": cleaned_part_number, "op": "Search"},
        timeout=timeout,
    )
    response.raise_for_status()
    return parse_search_html(
        response.text,
        part_number=cleaned_part_number,
        source_url=response.url,
    )


def query(part_number: str, timeout: int = DEFAULT_TIMEOUT) -> Dict:
    """Query one competitor part number."""
    with _new_session() as session:
        return _query_with_session(session, part_number, timeout)


def query_multiple(
    part_numbers: List[str],
    timeout: int = DEFAULT_TIMEOUT,
) -> List[Dict]:
    """Query multiple part numbers while reusing one HTTP session."""
    with _new_session() as session:
        return [
            _query_with_session(session, part_number, timeout)
            for part_number in part_numbers
        ]
