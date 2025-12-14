import requests
from bs4 import BeautifulSoup


class ExtractionError(Exception):
    pass


def extract_text(url: str) -> str:
    if not url or not isinstance(url, str):
        raise ValueError("URL must be a non-empty string")
    
    if not url.startswith(("http://", "https://")):
        raise ValueError(f"Invalid URL scheme. URL must start with http:// or https://: {url}")
    
    try:
        response = requests.get(url, timeout=30)
    except requests.exceptions.ConnectionError as e:
        raise ExtractionError(f"Failed to connect to URL: {url}. Error: {e}")
    except requests.exceptions.Timeout as e:
        raise ExtractionError(f"Request timed out for URL: {url}. Error: {e}")
    except requests.exceptions.RequestException as e:
        raise ExtractionError(f"Failed to fetch URL: {url}. Error: {e}")
    
    if response.status_code != 200:
        raise ExtractionError(f"HTTP request failed with status code {response.status_code} for URL: {url}")
    
    if not response.text:
        raise ExtractionError(f"Empty response body received from URL: {url}")
    
    try:
        soup = BeautifulSoup(response.text, "html.parser")
    except Exception as e:
        raise ExtractionError(f"Failed to parse HTML content from URL: {url}. Error: {e}")
    
    text = soup.get_text()
    
    if not text or not text.strip():
        raise ExtractionError(f"No text content extracted from URL: {url}")
    
    return text
