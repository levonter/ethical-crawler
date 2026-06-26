from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, HttpUrl, Field
from typing import Optional, List, Dict, Any
import httpx
import redis
import json
import os
from dotenv import load_dotenv
from urllib.parse import urlparse, urljoin
from robotexclusionrulesparser import RobotExclusionRulesParser
import uuid
from datetime import datetime
import validators

load_dotenv("../.env")

app = FastAPI(
    title="Ethical Crawler API",
    description="A whitehat web scraping API with ethical controls",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration
QUEUE_SERVICE_URL = os.getenv("QUEUE_SERVICE_URL", "http://localhost:8001")
SCRAPER_SERVICE_URL = os.getenv("SCRAPER_SERVICE_URL", "http://localhost:8002")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")
USER_AGENT = os.getenv("USER_AGENT", "EthicalCrawler-MVP/1.0")

# Redis client
redis_client = redis.from_url(REDIS_URL, decode_responses=True)

# Cache for robots.txt parsers
robots_cache: Dict[str, RobotExclusionRulesParser] = {}


# Models
class ScrapeRequest(BaseModel):
    url: HttpUrl
    format: str = Field(default="markdown", pattern="^(html|markdown|text)$")
    screenshot: bool = False
    wait_for_selector: Optional[str] = None
    timeout: int = Field(default=30000, ge=1000, le=120000)


class CrawlRequest(BaseModel):
    start_url: HttpUrl
    max_pages: int = Field(default=10, ge=1, le=100)
    max_depth: int = Field(default=3, ge=1, le=5)
    same_domain_only: bool = True
    patterns_include: Optional[List[str]] = None
    patterns_exclude: Optional[List[str]] = None


class WhitelistRequest(BaseModel):
    domain: str


class JobResponse(BaseModel):
    job_id: str
    status: str
    created_at: str
    url: Optional[str] = None
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


# Helper functions
def get_domain(url: str) -> str:
    """Extract domain from URL"""
    parsed = urlparse(str(url))
    return parsed.netloc


async def check_robots_txt(url: str) -> bool:
    """Check if URL is allowed by robots.txt"""
    domain = get_domain(url)

    if domain not in robots_cache:
        robots_url = f"{urlparse(str(url)).scheme}://{domain}/robots.txt"

        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(robots_url, timeout=10.0)

                if response.status_code == 200:
                    parser = RobotExclusionRulesParser()
                    parser.parse(response.text)
                    robots_cache[domain] = parser
                else:
                    # No robots.txt, allow everything
                    parser = RobotExclusionRulesParser()
                    parser.parse("")
                    robots_cache[domain] = parser
        except Exception as e:
            print(f"Error fetching robots.txt for {domain}: {e}")
            # On error, allow everything
            parser = RobotExclusionRulesParser()
            parser.parse("")
            robots_cache[domain] = parser

    parser = robots_cache[domain]
    return parser.is_allowed(USER_AGENT, str(url))


async def check_whitelist(domain: str) -> bool:
    """Check if domain is whitelisted"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{QUEUE_SERVICE_URL}/whitelist/check",
                params={"domain": domain}
            )
            return response.json().get("allowed", False)
    except Exception as e:
        print(f"Error checking whitelist: {e}")
        return False


async def scrape_url(url: str, request: ScrapeRequest) -> Dict[str, Any]:
    """Call scraper service to scrape a URL"""
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            f"{SCRAPER_SERVICE_URL}/scrape",
            json={
                "url": str(url),
                "format": request.format,
                "screenshot": request.screenshot,
                "waitForSelector": request.wait_for_selector,
                "timeout": request.timeout
            }
        )

        if response.status_code == 429:
            raise HTTPException(status_code=429, detail=response.json())

        response.raise_for_status()
        return response.json()


# API Routes

@app.get("/")
def root():
    """API root endpoint"""
    return {
        "name": "Ethical Crawler API",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "scrape": "/api/scrape",
            "crawl": "/api/crawl",
            "job_status": "/api/job/{job_id}",
            "whitelist": "/api/whitelist"
        }
    }


@app.get("/health")
def health_check():
    """Health check endpoint"""
    try:
        redis_client.ping()
        redis_ok = True
    except:
        redis_ok = False

    return {
        "status": "healthy" if redis_ok else "degraded",
        "service": "api-server",
        "redis": "connected" if redis_ok else "disconnected",
        "timestamp": datetime.utcnow().isoformat()
    }


@app.post("/api/scrape", response_model=Dict[str, Any])
async def scrape_page(request: ScrapeRequest):
    """
    Scrape a single web page

    - Checks domain whitelist
    - Validates robots.txt compliance
    - Respects rate limits
    - Returns content in requested format
    """
    url = str(request.url)
    domain = get_domain(url)

    # Validate domain
    if not validators.domain(domain):
        raise HTTPException(status_code=400, detail="Invalid domain")

    # Check whitelist
    if not await check_whitelist(domain):
        raise HTTPException(
            status_code=403,
            detail=f"Domain '{domain}' is not whitelisted. Add it via /api/whitelist/add"
        )

    # Check robots.txt
    if not await check_robots_txt(url):
        raise HTTPException(
            status_code=403,
            detail=f"URL is disallowed by robots.txt"
        )

    # Scrape the page
    try:
        result = await scrape_url(url, request)
        return result
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 429:
            raise HTTPException(
                status_code=429,
                detail="Rate limited. Please try again later."
            )
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/crawl")
async def crawl_pages(request: CrawlRequest, background_tasks: BackgroundTasks):
    """
    Crawl multiple pages starting from a URL

    - Creates a background job
    - Respects max_pages and max_depth limits
    - Can be restricted to same domain
    - Returns job_id for tracking progress
    """
    job_id = str(uuid.uuid4())

    # Store job in Redis
    job_data = {
        "job_id": job_id,
        "status": "pending",
        "created_at": datetime.utcnow().isoformat(),
        "start_url": str(request.start_url),
        "max_pages": request.max_pages,
        "max_depth": request.max_depth,
        "same_domain_only": request.same_domain_only,
        "pages_scraped": 0,
        "results": []
    }

    redis_client.setex(
        f"job:{job_id}",
        3600,  # 1 hour expiration
        json.dumps(job_data)
    )

    # Add to background tasks
    background_tasks.add_task(
        process_crawl_job,
        job_id,
        request
    )

    return {
        "job_id": job_id,
        "status": "pending",
        "message": "Crawl job started. Check /api/job/{job_id} for progress"
    }


@app.get("/api/job/{job_id}", response_model=JobResponse)
async def get_job_status(job_id: str):
    """Get the status of a crawl job"""
    job_data = redis_client.get(f"job:{job_id}")

    if not job_data:
        raise HTTPException(status_code=404, detail="Job not found")

    return json.loads(job_data)


@app.get("/api/whitelist")
async def get_whitelist():
    """Get list of whitelisted domains"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{QUEUE_SERVICE_URL}/whitelist")
            return response.json()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/whitelist/add")
async def add_to_whitelist(request: WhitelistRequest):
    """Add a domain to the whitelist (admin endpoint)"""

    # Validate domain
    if not validators.domain(request.domain):
        raise HTTPException(status_code=400, detail="Invalid domain format")

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{QUEUE_SERVICE_URL}/whitelist/add",
                json={"domain": request.domain}
            )
            return response.json()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Background task for crawling
async def process_crawl_job(job_id: str, request: CrawlRequest):
    """Process a crawl job in the background"""

    # Update job status
    job_data = json.loads(redis_client.get(f"job:{job_id}"))
    job_data["status"] = "running"
    redis_client.setex(f"job:{job_id}", 3600, json.dumps(job_data))

    visited = set()
    to_visit = [(str(request.start_url), 0)]  # (url, depth)
    results = []
    start_domain = get_domain(str(request.start_url))

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            while to_visit and len(visited) < request.max_pages:
                url, depth = to_visit.pop(0)

                if url in visited or depth > request.max_depth:
                    continue

                # Check domain restriction
                if request.same_domain_only and get_domain(url) != start_domain:
                    continue

                visited.add(url)

                try:
                    # Scrape the page
                    scrape_req = ScrapeRequest(url=url, format="markdown")
                    result = await scrape_url(url, scrape_req)
                    results.append({
                        "url": url,
                        "title": result.get("title"),
                        "depth": depth
                    })

                    # Extract links for next level
                    if depth < request.max_depth:
                        links = result.get("links", [])
                        for link in links:
                            if link not in visited:
                                to_visit.append((link, depth + 1))

                    # Update progress
                    job_data["pages_scraped"] = len(visited)
                    job_data["results"] = results
                    redis_client.setex(f"job:{job_id}", 3600, json.dumps(job_data))

                except Exception as e:
                    print(f"Error scraping {url}: {e}")
                    continue

        # Mark job as completed
        job_data["status"] = "completed"
        job_data["pages_scraped"] = len(visited)
        job_data["results"] = results
        redis_client.setex(f"job:{job_id}", 3600, json.dumps(job_data))

    except Exception as e:
        # Mark job as failed
        job_data["status"] = "failed"
        job_data["error"] = str(e)
        redis_client.setex(f"job:{job_id}", 3600, json.dumps(job_data))


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run(app, host="0.0.0.0", port=port)
