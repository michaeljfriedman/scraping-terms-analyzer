import httpx
import logging
from http import HTTPStatus
from bs4 import BeautifulSoup
from urllib.parse import urljoin

# Set up a default logger
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


class ForbiddenRequestError(Exception):
    """Raised when a request is forbidden (HTTP 401 or 403)."""
    pass


class ExtractionError(Exception):
    """Custom exception for extraction failures."""
    pass


async def find_terms_urls(url: str, keywords: list[str]) -> list[str]:
    """
    Fetches the given URL asynchronously, searches the HTML footer for anchor
    tags whose visible text contains any of the provided keywords, and returns
    the matching href URLs.
    """
    logger.info(f"Starting find_terms_urls for URL: {url}")

    href_tag = "href"
    anchor_tag = "a"

    # Input validation
    logger.info("Validating input...")
    if not isinstance(url, str) or not url.strip():
        raise ValueError("`url` must be a non-empty string.")

    if not isinstance(keywords, list) or not all(
            isinstance(k, str) and k.strip() for k in keywords):
        raise ValueError("`keywords` must be a list of non-empty strings.")

    keywords_lower = [k.lower() for k in keywords]
    logger.info(f"Keywords to search for: {keywords_lower}")

    # Fetch the page asynchronously
    logger.info("Fetching page...")
    try:
        async with httpx.AsyncClient(timeout=10.0,
                                     follow_redirects=True) as client:
            response = await client.get(url)
            response.raise_for_status()
            html = response.text
        logger.info(f"Successfully fetched page: {url}")
    except httpx.HTTPStatusError as e:
        status = HTTPStatus(e.response.status_code)
        logger.error(f"HTTP status error: {status.value} for URL: {url}")

        if status in (HTTPStatus.UNAUTHORIZED, HTTPStatus.FORBIDDEN):
            raise ForbiddenRequestError(
                f"Access forbidden when fetching '{url}': HTTP {status.value}"
            ) from e

        raise RuntimeError(
            f"Failed to fetch URL '{url}': HTTP {status.value}") from e
    except httpx.RequestError as e:
        logger.error(f"Request error for URL: {url} - {e}")
        raise RuntimeError(f"Failed to fetch URL '{url}': {e}") from e
    except Exception as e:
        logger.error(f"Unexpected error for URL: {url} - {e}")
        raise RuntimeError(
            f"Unexpected error while fetching '{url}': {e}") from e

    # Parse HTML
    logger.info("Parsing HTML...")
    try:
        soup = BeautifulSoup(html, "html.parser")
        logger.info("HTML parsed successfully: {html}".format(
            html=" ".join(str(soup).split())))
    except Exception as e:
        logger.error(f"Failed to parse HTML from '{url}'")
        raise RuntimeError(f"Failed to parse HTML from '{url}': {e}") from e

    matches: list[str] = []

    # Find anchor tags
    logger.info("Searching for anchor tags...")
    try:
        anchors = soup.find_all(anchor_tag)
        logger.info(f"Found {len(anchors)} anchor tags")
    except Exception as e:
        logger.error("Failed to search for anchor tags in footer")
        raise RuntimeError(
            "Failed to search for anchor tags in footer.") from e

    # Filter anchors by keywords
    logger.info("Filtering anchors by keywords...")
    for a in anchors:
        text = (a.get_text() or "").strip().lower()
        href = a.get(href_tag)

        if not href:
            continue

        if any(keyword in text for keyword in keywords_lower):
            full_url = urljoin(url, href)
            matches.append(full_url)
            logger.info(f"Match found: {full_url}")

    logger.info(f"Total matches found: {len(matches)}")
    return matches


async def extract_text(url: str) -> str:
    """
    Asynchronously fetches a URL and extracts its text content.

    Raises:
        ValueError: If the URL is invalid.
        ExtractionError: If fetching or parsing fails, or no text is extracted.
    """
    # Validate URL
    if not url or not isinstance(url, str):
        raise ValueError("URL must be a non-empty string")

    if not url.startswith(("http://", "https://")):
        raise ValueError(
            f"Invalid URL scheme. URL must start with http:// or https://: {url}"
        )

    # Fetch page asynchronously
    try:
        async with httpx.AsyncClient(timeout=30.0,
                                     follow_redirects=True) as client:
            response = await client.get(url)
            response.raise_for_status()
            html = response.text
    except httpx.HTTPStatusError as e:
        raise ExtractionError(
            f"HTTP request failed with status code {e.response.status_code} for URL: {url}"
        ) from e
    except httpx.RequestError as e:
        raise ExtractionError(f"Failed to fetch URL: {url}. Error: {e}") from e
    except Exception as e:
        raise ExtractionError(
            f"Unexpected error while fetching URL: {url}. Error: {e}") from e

    if not html:
        raise ExtractionError(f"Empty response body received from URL: {url}")

    # Parse HTML
    try:
        soup = BeautifulSoup(html, "html.parser")
    except Exception as e:
        raise ExtractionError(
            f"Failed to parse HTML content from URL: {url}. Error: {e}") from e

    # Extract text
    text = soup.get_text()
    if not text or not text.strip():
        raise ExtractionError(f"No text content extracted from URL: {url}")

    # Minify text
    minified_text = " ".join(text.split()).replace("\"", "").replace("'", "")
    return minified_text
