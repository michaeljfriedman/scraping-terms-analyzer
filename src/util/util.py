import httpx
import json
import logging
from bs4 import BeautifulSoup
from http import HTTPStatus
import os
from openai import AsyncOpenAI
from openai.types.responses import Response
from typing import Any
from urllib.parse import urljoin

# Set up a default logger
logger = logging.getLogger("app")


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
        logger.error(f"HTTP status error: {status.value} for URL: {url}")

        if status in (HTTPStatus.UNAUTHORIZED, HTTPStatus.FORBIDDEN):
            raise ForbiddenRequestError(
                f"Access forbidden when fetching '{url}': HTTP {status.value}"
            ) from e

        raise RuntimeError(
            f"Failed to fetch URL '{url}': HTTP {status.value}") from e
    except Exception as e:
        logger.error(f"Unexpected error for URL: {url} - {e}")
        raise RuntimeError(
            f"Unexpected error while fetching '{url}': {e}") from e

    # Parse HTML
    try:
        soup = BeautifulSoup(html, "html.parser")
    except Exception as e:
        logger.error(f"Failed to parse HTML from '{url}'")
        raise RuntimeError(f"Failed to parse HTML from '{url}': {e}") from e

    matches: list[str] = []

    # Find anchor tags
    try:
        anchors = soup.find_all(anchor_tag)
    except Exception as e:
        logger.error("Failed to search for anchor tags in footer")
        raise RuntimeError(
            "Failed to search for anchor tags in footer.") from e

    # Filter anchors by keywords
    for a in anchors:
        text = (a.get_text() or "").strip().lower()
        href = a.get(href_tag)

        if not href:
            continue

        if any(keyword in text for keyword in keywords_lower):
            full_url = urljoin(url, href)
            if full_url not in matches:
                matches.append(full_url)

    logger.info(
        f"Completed find_terms_urls for URL: {url}. Matches found: {len(matches)}"
    )
    return matches


async def extract_text(url: str) -> str:
    """
    Asynchronously fetches a URL and extracts its text content.

    Raises:
        ValueError: If the URL is invalid.
        ExtractionError: If fetching or parsing fails, or no text is extracted.
        ForbiddenRequestError: If the HTTP request is forbidden (401 or 403).
    """
    logger.info("Starting text extraction for URL: %s", url)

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
        status = e.response.status_code
        logger.error("HTTP error %s while fetching URL: %s", status, url)
        if status in (HTTPStatus.UNAUTHORIZED, HTTPStatus.FORBIDDEN):
            raise ForbiddenRequestError(
                f"Request forbidden with status code {status} for URL: {url}"
            ) from e
        raise ExtractionError(
            f"HTTP request failed with status code {status} for URL: {url}"
        ) from e
    except Exception as e:
        logger.error("Unexpected error while fetching URL: %s, Error: %s", url,
                     e)
        raise ExtractionError(
            f"Unexpected error while fetching URL: {url}. Error: {e}") from e

    if not html:
        logger.error("Empty response body received from URL: %s", url)
        raise ExtractionError(f"Empty response body received from URL: {url}")

    # Parse HTML
    try:
        soup = BeautifulSoup(html, "html.parser")
    except Exception as e:
        logger.error("Failed to parse HTML for URL: %s", url)
        raise ExtractionError(
            f"Failed to parse HTML content from URL: {url}. Error: {e}") from e

    # Extract text
    text = soup.get_text()
    if not text or not text.strip():
        logger.error("No text content extracted from URL: %s", url)
        raise ExtractionError(f"No text content extracted from URL: {url}")

    # Minify text
    minified_text = " ".join(text.split()).replace("\"", "").replace("'", "")

    logger.info("Completed text extraction for URL: %s", url)
    return minified_text


async def analyze(text: str, model: str = "gpt-5-nano") -> dict[str, Any]:
    """
    Analyze input text using the OpenAI Responses API.

    Args:
        text: User-provided text to analyze.
        model: OpenAI model name (defaults to "gpt-5-nano").

    Returns:
        Parsed response as a dictionary.

    Raises:
        ValueError: If inputs are invalid.
        RuntimeError: If the OpenAI response cannot be parsed.
    """
    api_key = os.environ.get("OPENAI_API_KEY")
    client = AsyncOpenAI(api_key=api_key)
    system_prompt = """
    You are tasked to evaluate a terms of service from a website. You will be provided the terms
    of service text. Read them and determine if they prohibit web scraping. Output your answer
    in JSON in the following format:

    { "scraping_allowed": boolean, "excerpt": string | null }

    "scraping_allowed" should be true if scraping is allowed or there is no indication in the
    terms about a scraping policy, and false if not. "excerpt" should contain a string text snippet
    from the terms that indicates whether scraping is allowed or not. If there was no indication
    in the terms, it should be null.

    The next user message will contain the terms of service text.
    """

    # Validation
    if not isinstance(text, str) or not text.strip():
        raise ValueError("text must be a non-empty string")

    if not isinstance(model, str) or not model.strip():
        raise ValueError("model must be a non-empty string")

    logger.info("Starting analysis", extra={"model": model})

    try:
        response: Response = await client.responses.create(
            model=model,
            input=[
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": text
                },
            ],
        )
    except Exception as e:
        logger.error("OpenAI API call failed", exc_info=e)
        raise RuntimeError(f"OpenAI API call failed: {e}")

    # Parse response
    for output_item in response.output or []:
        for content_item in output_item.content or []:
            if content_item.type == "output_text":
                text_output = content_item.text
                try:
                    response_dict = json.loads(text_output)
                    logger.info("Analysis completed successfully")
                    return response_dict
                except Exception as e:
                    logger.error("Failed to parse OpenAI response", exc_info=e)
                    raise RuntimeError(f"Unable to parse OpenAI response {e}")

    logger.error("No valid output found in OpenAI response")
    raise RuntimeError("No valid output found in OpenAI response")
