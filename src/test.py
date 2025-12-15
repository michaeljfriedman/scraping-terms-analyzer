import asyncio
import json
import logging
import sys
from typing import Any
from util.util import find_terms_urls

logging.basicConfig(
    level=logging.INFO,
    stream=sys.stdout,  # print to stdout
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")


async def test_find_terms_urls(
        dataset: list[dict[str, Any]],
        keywords: list[str]) -> dict[str, dict[str, Any]]:
    """
    Evaluates a dataset of URLs and expected terms URLs using provided keywords.
    """
    results: dict[str, dict[str, Any]] = {}

    for idx, entry in enumerate(dataset):
        url = str(entry.get("url"))
        expected_terms_urls = entry.get("terms_urls", [])

        # Handle duplicate URLs safely by making the key unique
        result_key = f"{url}#{idx}"

        try:
            actual_terms_urls = await find_terms_urls(url, keywords)
            exception_text = None
        except Exception as e:
            actual_terms_urls = []
            exception_text = str(e)

        results[result_key] = {
            "url": url,
            "actual_terms_urls": actual_terms_urls,
            "expected_terms_urls": expected_terms_urls,
            "exception": exception_text,
        }

    return results


async def main():
    if len(sys.argv) != 3:
        print(
            "Usage: python script.py <dataset_file.json> <keywords_file.json>")
        sys.exit(1)

    dataset_file = sys.argv[1]
    keywords_file = sys.argv[2]

    # Load dataset
    try:
        with open(dataset_file, "r", encoding="utf-8") as f:
            dataset = json.load(f)
    except Exception as e:
        print(f"Failed to read dataset file '{dataset_file}': {e}")
        sys.exit(1)

    # Load keywords
    try:
        with open(keywords_file, "r", encoding="utf-8") as f:
            keywords = json.load(f)
            if not isinstance(keywords, list) or not all(
                    isinstance(k, str) for k in keywords):
                raise ValueError(
                    "Keywords file must contain a list of strings.")
    except Exception as e:
        print(f"Failed to read keywords file '{keywords_file}': {e}")
        sys.exit(1)

    results = await test_find_terms_urls(dataset, keywords)

    # Print results as JSON
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
