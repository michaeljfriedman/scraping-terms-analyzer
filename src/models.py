from pydantic import BaseModel
from typing import Any

PROHIBITED = "prohibited"
ALLOWED = "allowed"
UNDETERMINABLE = "undeterminable"

class AnalyzeScrapingTermsRequest(BaseModel):
    url: str


class AnalyzeScrapingTermsResponse(BaseModel):
    overall_scraping_policy: str
    terms: list[dict[str, Any]]
