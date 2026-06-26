# API Server (Python/FastAPI)

Main REST API for the Ethical Crawler system. Orchestrates scraping jobs and enforces ethical controls.

## Features

- **Robots.txt Compliance**: Validates URLs against robots.txt rules
- **Domain Whitelist**: Only allows scraping of approved domains
- **Job Management**: Background job processing for large crawls
- **Rate Limiting**: Coordinates with queue service for request throttling
- **Multiple Formats**: Returns data as HTML, Markdown, or text

## API Endpoints

### Core Endpoints

**Scrape Single Page**
```bash
POST /api/scrape
{
  "url": "https://example.com",
  "format": "markdown",
  "screenshot": false,
  "timeout": 30000
}
```

**Crawl Multiple Pages**
```bash
POST /api/crawl
{
  "start_url": "https://example.com",
  "max_pages": 10,
  "max_depth": 3,
  "same_domain_only": true
}
```

**Check Job Status**
```bash
GET /api/job/{job_id}
```

### Whitelist Management

**Get Whitelist**
```bash
GET /api/whitelist
```

**Add Domain to Whitelist**
```bash
POST /api/whitelist/add
{
  "domain": "newsite.com"
}
```

### System

**Health Check**
```bash
GET /health
```

## Ethical Controls

### 1. Robots.txt Validation
Every URL is checked against the site's robots.txt before scraping:
```python
# Automatically fetches and caches robots.txt
# Blocks requests to disallowed paths
```

### 2. Domain Whitelisting
Only domains in the whitelist can be scraped:
```json
{
  "allowed_domains": ["example.com", "yoursite.com"]
}
```

### 3. Rate Limiting
Coordinates with queue service to enforce delays between requests.

## Running Locally

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run the server
uvicorn main:app --reload
```

## Environment Variables

- `PORT` - API server port (default: 8000)
- `REDIS_URL` - Redis connection URL
- `QUEUE_SERVICE_URL` - Queue service URL
- `SCRAPER_SERVICE_URL` - Scraper engine URL
- `USER_AGENT` - User agent string

## Response Examples

### Successful Scrape
```json
{
  "success": true,
  "url": "https://example.com",
  "title": "Example Domain",
  "markdown": "# Example Domain\n\nThis domain is for use in...",
  "links": ["https://example.com/more"],
  "metadata": {
    "statusCode": 200,
    "contentType": "text/html",
    "loadTime": 1234
  }
}
```

### Whitelist Error
```json
{
  "detail": "Domain 'example.org' is not whitelisted. Add it via /api/whitelist/add"
}
```

### Robots.txt Block
```json
{
  "detail": "URL is disallowed by robots.txt"
}
```

### Rate Limit
```json
{
  "detail": "Rate limited. Please try again later."
}
```
