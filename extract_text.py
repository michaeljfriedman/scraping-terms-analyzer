import requests
from bs4 import BeautifulSoup


class ExtractionError(Exception):
    """Custom exception for text extraction errors."""
    pass


def extract_text(url: str) -> str:
    """
    Extracts and returns the text content from the given URL.
    """
    if not url or not isinstance(url, str):
        raise ValueError("URL must be a non-empty string")

    if not url.startswith(("http://", "https://")):
        raise ValueError(
            f"Invalid URL scheme. URL must start with http:// or https://: {url}"
        )

    try:
        response = requests.get(url, timeout=30)
    except Exception as e:
        raise ExtractionError(f"Failed to fetch URL: {url}. Error: {e}")

    if response.status_code != 200:
        raise ExtractionError(
            f"HTTP request failed with status code {response.status_code} for URL: {url}"
        )

    if not response.text:
        raise ExtractionError(f"Empty response body received from URL: {url}")

    try:
        soup = BeautifulSoup(response.text, "html.parser")
    except Exception as e:
        raise ExtractionError(
            f"Failed to parse HTML content from URL: {url}. Error: {e}")

    text = soup.get_text()

    if not text or not text.strip():
        raise ExtractionError(f"No text content extracted from URL: {url}")

    minified_text = " ".join(text.split()).replace("\"", "").replace("'", "")
    return minified_text


def get_text():
    list = [
        'aliexpress.html', 'amazon.html', 'ebay.html', 'etsy.html',
        'walmart.html'
    ]
    for item in list:
        with open('data/' + item, 'r') as file:
            content = file.read()

        soup = BeautifulSoup(content, "html.parser")
        text = soup.get_text()
        minified_text = " ".join(text.split()).replace("\"",
                                                       "").replace("'", "")
        with open(item.split('.html')[0] + '.txt', 'w') as file:
            file.write(minified_text)


get_text()
