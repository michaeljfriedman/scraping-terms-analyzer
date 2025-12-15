import logging
from fastapi import APIRouter

from src.models import AnalyzeScrapingTermsRequest, AnalyzeScrapingTermsResponse

router = APIRouter(prefix="/v1", tags=["analyze"])
logger = logging.getLogger("app")


@router.post("/analyze-scraping-terms",
             response_model=AnalyzeScrapingTermsResponse)
async def analyze_scraping_terms(
        request: AnalyzeScrapingTermsRequest) -> AnalyzeScrapingTermsResponse:
    logger.info(
        f"Received analyze-scraping-terms request with {len(request.terms)} terms"
    )

    result = {}

    logger.info("Completed analyze-scraping-terms request")
    return AnalyzeScrapingTermsResponse(
        success=True, message="Analysis completed successfully", data=result)
