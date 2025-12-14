import httpx
from http import HTTPStatus
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import asyncio


class ForbiddenRequestError(Exception):
    """Raised when a request is forbidden (HTTP 401 or 403)."""
    pass


async def find_terms_url(url: str, keywords: list[str]) -> list[str]:
    """
    Fetches the given URL asynchronously, searches the HTML footer for anchor
    tags whose visible text contains any of the provided keywords, and returns
    the matching href URLs.
    """
    href_tag = "href"
    anchor_tag = "a"
    footer_tag = "footer"

    # Input validation
    if not isinstance(url, str) or not url.strip():
        raise ValueError("`url` must be a non-empty string.")

    if not isinstance(keywords, list) or not all(
            isinstance(k, str) and k.strip() for k in keywords):
        raise ValueError("`keywords` must be a list of non-empty strings.")

    keywords_lower = [k.lower() for k in keywords]

    # Fetch the page asynchronously
    try:
        async with httpx.AsyncClient(timeout=10.0,
                                     follow_redirects=True) as client:
            response = await client.get(url)
            response.raise_for_status()
            html = response.text
    except httpx.HTTPStatusError as e:
        status = HTTPStatus(e.response.status_code)

        if status in (HTTPStatus.UNAUTHORIZED, HTTPStatus.FORBIDDEN):
            raise ForbiddenRequestError(
                f"Access forbidden when fetching '{url}': HTTP {status.value}"
            ) from e

        raise RuntimeError(
            f"Failed to fetch URL '{url}': HTTP {status.value}") from e
    except httpx.RequestError as e:
        raise RuntimeError(f"Failed to fetch URL '{url}': {e}") from e
    except Exception as e:
        raise RuntimeError(
            f"Unexpected error while fetching '{url}': {e}") from e

    # Parse HTML
    try:
        soup = BeautifulSoup(html, "html.parser")
    except Exception as e:
        raise RuntimeError(f"Failed to parse HTML from '{url}': {e}") from e

    footer = soup.find(footer_tag)
    if footer is None:
        raise RuntimeError(f"No <footer> element found on page '{url}'.")

    matches: list[str] = []

    try:
        anchors = footer.find_all(anchor_tag)
    except Exception as e:
        raise RuntimeError(
            "Failed to search for anchor tags in footer.") from e

    for a in anchors:
        text = (a.get_text() or "").strip().lower()
        href = a.get(href_tag)

        if not href:
            continue

        if any(keyword in text for keyword in keywords_lower):
            matches.append(urljoin(url, href))

    return matches


results = asyncio.run(
    find_terms_url("https://example.com", ["terms", "privacy", "policy"]))
print(results)
