import asyncio
import httpx
import json
import os
import sys
from typing import Any
from util.util import find_terms_urls, extract_text, analyze, ForbiddenRequestError
from logging_config import setup_logging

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


async def main():
    if len(sys.argv) != 5:
        print(
            "Usage: python script.py <ecommerce_dataset_file.json> <terms_dataset_folder.json> <keywords_file.json> <base_url>"
        )
        sys.exit(1)

    ecommerce_dataset_file = sys.argv[1]
    terms_dataset_folder = sys.argv[2]
    keywords_file = sys.argv[3]
    base_url = sys.argv[4]

    # Load ecommerce dataset
    try:
        with open(ecommerce_dataset_file, "r", encoding="utf-8") as f:
            ecommerce_dataset = json.load(f)
    except Exception as e:
        logger.info(
            f"Failed to read dataset file '{ecommerce_dataset_file}': {e}")
        sys.exit(1)

    # Load terms dataset
    terms_dataset = load_texts_from_folder(terms_dataset_folder)

    # Load keywords
    try:
        with open(keywords_file, "r", encoding="utf-8") as f:
            keywords = json.load(f)
            if not isinstance(keywords, list) or not all(
                    isinstance(k, str) for k in keywords):
                raise ValueError(
                    "Keywords file must contain a list of strings.")
    except Exception as e:
        logger.info(f"Failed to read keywords file '{keywords_file}': {e}")
        sys.exit(1)

    # Test find_terms_urls
    # logger.info("Testing find_terms_urls...")
    # results = await test_find_terms_urls(ecommerce_dataset, keywords)
    # logger.info(json.dumps(results, indent=2))

    # # Test find_and_extract_terms
    # logger.info("Testing find_and_extract_terms...")
    # results = await test_find_and_extract_terms(ecommerce_dataset, keywords)
    # logger.info(json.dumps(results, indent=2))

    # Test analyze with previous results
    # logger.info("Testing analyze with previous results...")
    # terms_documents = [
    #     result["extracted_texts"][url] for result in results
    #     for url in result["extracted_texts"] if result["extracted_texts"][url]
    # ]
    # results = await test_analyze(terms_documents)
    # logger.info(json.dumps(results, indent=2))

    # Test analyze with dataset from command line argument
    # logger.info("Testing analyze with dataset from command line argument...")
    # results = await test_analyze(terms_dataset)
    # logger.info(json.dumps(results, indent=2))

    # Test analyze_scraping_terms
    logger.info("Testing analyze_scraping_terms...")
    results = await test_analyze_scraping_terms(ecommerce_dataset, base_url)
    logger.info(json.dumps(results, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
