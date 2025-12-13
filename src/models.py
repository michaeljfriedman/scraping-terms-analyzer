from pydantic import BaseModel
from typing import Any, Optional


class AnalyzeScrapingTermsRequest(BaseModel):
    terms: list[str]
    options: Optional[dict[str, Any]] = None


class AnalyzeScrapingTermsResponse(BaseModel):
    success: bool
    message: str
    data: Optional[dict[str, Any]] = None


class HealthResponse(BaseModel):
    status: str
    version: str
