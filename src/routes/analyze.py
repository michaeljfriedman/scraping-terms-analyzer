import logging
from fastapi import APIRouter
from src.models import AnalyzeScrapingTermsRequest, AnalyzeScrapingTermsResponse, ALLOWED, PROHIBITED, UNDETERMINABLE
from src.util.util import find_terms_urls, extract_text, analyze, ForbiddenRequestError

router = APIRouter(prefix="/v1", tags=["analyze"])
logger = logging.getLogger("app")

TERMS_KEYWORDS = [
  "terms",
  "conditions",
  "agreement",
  "legal",
  "policy"
]


@router.post(
    "/analyze-scraping-terms",
    response_model=AnalyzeScrapingTermsResponse,
)
async def analyze_scraping_terms(
    request: AnalyzeScrapingTermsRequest, ) -> AnalyzeScrapingTermsResponse:
    logger.info(
        "Received analyze-scraping-terms request with url=%s",
        request.url,
    )

    # Find terms URLs
    try:
        terms_urls = await find_terms_urls(
            request.url,
            keywords=TERMS_KEYWORDS,
        )
    except ForbiddenRequestError as e:
        logger.warning("Forbidden while fetching base URL: %s", e)
        return AnalyzeScrapingTermsResponse(
            overall_scraping_policy=PROHIBITED,
            terms=[{
                "url": request.url,
                "scraping_policy": PROHIBITED,
                "excerpt": str(e),
            }],
        )
    except Exception:
        logger.exception("Error while finding terms URLs")
        return AnalyzeScrapingTermsResponse(
            overall_scraping_policy=UNDETERMINABLE,
            terms=[],
        )

    # No terms URLs found
    if not terms_urls:
        logger.info("No terms URLs found")
        return AnalyzeScrapingTermsResponse(
            overall_scraping_policy=UNDETERMINABLE,
            terms=[],
        )

    terms: list[dict[str, str]] = []

    # Process each terms URL
    for terms_url in terms_urls:
        # Extract text
        try:
            text = await extract_text(terms_url)
        except ForbiddenRequestError as e:
            logger.warning("Forbidden while extracting terms URL: %s",
                           terms_url)
            terms.append({
                "url": terms_url,
                "scraping_policy": PROHIBITED,
                "excerpt": str(e),
            })
            continue
        except Exception as e:
            logger.exception("Error extracting text from %s", terms_url)
            terms.append({
                "url": terms_url,
                "scraping_policy": UNDETERMINABLE,
                "excerpt": str(e),
            })
            continue

        # Analyze extracted text
        try:
            analysis_result = await analyze(text)
            scraping_allowed = analysis_result["scraping_allowed"]
            excerpt = analysis_result["excerpt"]

            if scraping_allowed:
                scraping_policy = ALLOWED
            elif not scraping_allowed:
                scraping_policy = PROHIBITED
            else:
                scraping_policy = UNDETERMINABLE

            terms.append({
                "url": terms_url,
                "scraping_policy": scraping_policy,
                "excerpt": excerpt,
            })
        except Exception as e:
            logger.exception("Error analyzing terms text for %s", terms_url)
            terms.append({
                "url": terms_url,
                "scraping_policy": UNDETERMINABLE,
                "excerpt": str(e),
            })

    # Determine overall scraping policy
    policies = {term["scraping_policy"] for term in terms}

    if PROHIBITED in policies:
        overall = PROHIBITED
    elif ALLOWED in policies:
        overall = ALLOWED
    else:
        overall = UNDETERMINABLE

    logger.info("Completed analyze-scraping-terms request")

    return AnalyzeScrapingTermsResponse(
        overall_scraping_policy=overall,
        terms=terms,
    )
