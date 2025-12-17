import argparse
import asyncio
import httpx
import json
import logging
import os
from typing import Any
from util.util import find_terms_urls, extract_text, analyze, ForbiddenRequestError
from logging.handlers import RotatingFileHandler


def setup_logging(log_level: str = "INFO") -> logging.Logger:
    logger = logging.getLogger("test")
    logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))

    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S")

    file_handler = RotatingFileHandler("test.log",
                                       maxBytes=10 * 1024 * 1024,
                                       backupCount=5)
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    logger.addHandler(file_handler)

    return logger


# Set up logging
log_level = os.getenv("LOG_LEVEL", "INFO")
logger = setup_logging(log_level)


async def test_find_terms_urls(dataset: list[dict[str, Any]],
                               keywords: list[str]) -> list[dict[str, Any]]:
    """
    Evaluates a dataset of URLs and expected terms URLs using provided keywords.
    """
    results: list[dict[str, Any]] = []

    for entry in dataset:
        url = str(entry.get("url"))
        expected_terms_urls = entry.get("terms_urls", [])

        try:
            actual_terms_urls = await find_terms_urls(url, keywords)
            exception_text = None
        except Exception as e:
            actual_terms_urls = []
            exception_text = str(e)

        results.append({
            "url": url,
            "actual_terms_urls": actual_terms_urls,
            "expected_terms_urls": expected_terms_urls,
            "exception": exception_text,
        })

    return results


async def test_find_and_extract_terms(
        dataset: list[dict[str,
                           Any]], keywords: list[str]) -> list[dict[str, Any]]:
    """
    Evaluates a dataset of URLs and expected terms URLs using provided keywords,
    and extracts the text from each found terms URL.
    
    Returns a dict keyed by unique URL identifiers, with each entry containing:
        - actual_terms_urls: list of URLs found (or [] if exception)
        - expected_terms_urls: list of expected URLs from dataset
        - extracted_texts: dict mapping each actual terms URL to its extracted text
        - exception: exception text if any
    """
    try:
        # Find terms URLs
        results = await test_find_terms_urls(dataset, keywords)
    except Exception as e:
        logger.info(f"Error in test_find_terms_urls: {e}")
        return []

    # Extract text from each found terms URL
    for result in results:
        extracted_texts = {}
        exception_messages = []

        for terms_url in result.get("actual_terms_urls", []):
            try:
                text = await extract_text(terms_url)
                extracted_texts[terms_url] = text
            except ForbiddenRequestError as e:
                logger.info(f"Forbidden request for {terms_url}: {e}")
                extracted_texts[terms_url] = ""
                exception_messages.append(str(e))
            except Exception as e:
                logger.info(f"Error extracting text from {terms_url}: {e}")
                extracted_texts[terms_url] = ""
                exception_messages.append(str(e))

        # Add extracted texts and exceptions to results
        result["extracted_texts"] = extracted_texts
        result["exception"] = "; ".join(
            exception_messages) if exception_messages else None

    return results


async def test_analyze(terms_documents: list[str]) -> list[dict[str, Any]]:
    """
    Test helper that runs analyze() against multiple documents concurrently.

    Args:
        terms_documents: List of text documents to analyze.

    Returns:
        List of OpenAI response dicts, one per document.
    """

    # Validation
    if not isinstance(terms_documents, list):
        logger.error("terms_documents is not a list")
        raise ValueError("terms_documents must be a list of strings")

    if not terms_documents:
        logger.warning("terms_documents is empty")
        return []

    for i, doc in enumerate(terms_documents):
        if not isinstance(doc, str) or not doc.strip():
            logger.error("Invalid document at index %s", i)
            raise ValueError(
                f"terms_documents[{i}] must be a non-empty string")

    logger.info(
        "Running analyze() on %d documents",
        len(terms_documents),
    )

    # Run async tasks
    tasks = [analyze(text=doc) for doc in terms_documents]

    try:
        results = await asyncio.gather(*tasks)
    except Exception as e:
        logger.exception("One or more analyze() calls failed")
        raise RuntimeError(f"One or more analyze() calls failed: {e}")

    return results


async def test_analyze_scraping_terms(
    dataset: list[dict[str, Any]],
    base_url: str,
) -> list[dict[str, Any]]:
    """
    Evaluates a dataset of URLs by calling the analyze scraping terms API.
    """
    results: list[dict[str, Any]] = []

    async with httpx.AsyncClient(base_url=base_url) as client:
        for entry in dataset:
            url = str(entry.get("url"))

            try:
                response = await client.post("/v1/analyze-scraping-terms",
                                             json={"url": url},
                                             timeout=30.0)
                response.raise_for_status()
                result = response.json()
                exception_text = None
            except Exception as e:
                logger.error(f"Error analyzing scraping terms for {url}: {e}")
                result = {}
                exception_text = str(e)

            results.append({
                "url": url,
                "response": result,
                "exception": exception_text,
            })

    return results


def load_texts_from_folder(folder_path: str) -> list[str]:
    """
    Loads all text files from a given folder and returns their contents as a list of strings.
    """
    texts: list[str] = []

    for filename in sorted(os.listdir(folder_path)):
        if filename.endswith(".txt"):
            file_path = os.path.join(folder_path, filename)
            with open(file_path, "r", encoding="utf-8") as f:
                texts.append(f.read())

    return texts


# Run tests
async def main():
    parser = argparse.ArgumentParser(description="Run async test helpers")

    parser.add_argument(
        "-e",
        "--ecommerce-dataset",
        help="Path to ecommerce dataset JSON file",
    )
    parser.add_argument(
        "-t",
        "--terms-dataset-folder",
        help="Folder containing .txt terms documents",
    )
    parser.add_argument(
        "-k",
        "--keywords",
        help="Path to keywords JSON file",
    )
    parser.add_argument(
        "-b",
        "--base-url",
        help="Base URL for analyze scraping terms API",
    )
    parser.add_argument(
        "--tests",
        nargs="*",
        help="Optional list of test functions to run",
    )

    args = parser.parse_args()

    # Test registry with required args
    test_registry = {
        "test_find_terms_urls": {
            "requires": ["ecommerce_dataset", "keywords"],
        },
        "test_find_and_extract_terms": {
            "requires": ["ecommerce_dataset", "keywords"],
        },
        "test_analyze": {
            "requires": ["terms_dataset_folder"],
        },
        "test_analyze_scraping_terms": {
            "requires": ["ecommerce_dataset", "base_url"],
        },
    }

    tests_to_run = args.tests or list(test_registry.keys())

    # Validate test names
    for test_name in tests_to_run:
        if test_name not in test_registry:
            raise ValueError(f"Unknown test '{test_name}'")

    # Validate required arguments per test
    for test_name in tests_to_run:
        for required_arg in test_registry[test_name]["requires"]:
            if getattr(args, required_arg) is None:
                raise ValueError(
                    f"{test_name} requires --{required_arg.replace('_', '-')}")

    # Load shared inputs lazily
    ecommerce_dataset = None
    keywords = None
    terms_dataset = None

    if args.ecommerce_dataset:
        with open(args.ecommerce_dataset, "r", encoding="utf-8") as f:
            ecommerce_dataset = json.load(f)

    if args.keywords:
        with open(args.keywords, "r", encoding="utf-8") as f:
            keywords = json.load(f)

    if args.terms_dataset_folder:
        terms_dataset = load_texts_from_folder(args.terms_dataset_folder)

    # Execute tests
    test_runners = {
        "test_find_terms_urls":
        lambda: test_find_terms_urls(ecommerce_dataset, keywords),
        "test_find_and_extract_terms":
        lambda: test_find_and_extract_terms(ecommerce_dataset, keywords),
        "test_analyze":
        lambda: test_analyze(terms_dataset),
        "test_analyze_scraping_terms":
        lambda: test_analyze_scraping_terms(ecommerce_dataset, args.base_url),
    }

    for test_name in tests_to_run:
        print(f"Running {test_name}...")

        runner = test_runners[test_name]
        results = await runner()

        print(json.dumps(results, indent=2), end="\n\n")


if __name__ == "__main__":
    asyncio.run(main())
