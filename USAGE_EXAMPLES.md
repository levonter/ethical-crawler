# Usage Examples

This document provides practical examples of using the Ethical Crawler MVP.

## Prerequisites

1. All services must be running (see README.md for setup)
2. Redis must be running
3. Domain must be whitelisted before scraping

## Quick Start

### 1. Add a Domain to Whitelist

Before scraping any domain, add it to the whitelist:

```bash
curl -X POST http://localhost:8000/api/whitelist/add \
  -H "Content-Type: application/json" \
  -d '{"domain": "example.com"}'
```

Response:
```json
{
  "success": true,
  "domain": "example.com"
}
```

### 2. Scrape a Single Page

#### Get Markdown Output

```bash
curl -X POST http://localhost:8000/api/scrape \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com",
    "format": "markdown"
  }' | jq
```

#### Get HTML Output

```bash
curl -X POST http://localhost:8000/api/scrape \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com",
    "format": "html"
  }' | jq
```

#### Get Plain Text

```bash
curl -X POST http://localhost:8000/api/scrape \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com",
    "format": "text"
  }' | jq
```

#### With Screenshot

```bash
curl -X POST http://localhost:8000/api/scrape \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com",
    "format": "markdown",
    "screenshot": true
  }' | jq
```

### 3. Crawl Multiple Pages

Start a crawl job:

```bash
curl -X POST http://localhost:8000/api/crawl \
  -H "Content-Type: application/json" \
  -d '{
    "start_url": "https://example.com",
    "max_pages": 5,
    "max_depth": 2,
    "same_domain_only": true
  }' | jq
```

Response:
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "pending",
  "message": "Crawl job started. Check /api/job/{job_id} for progress"
}
```

Check job status:
```bash
curl http://localhost:8000/api/job/550e8400-e29b-41d4-a716-446655440000 | jq
```

Response:
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "running",
  "created_at": "2026-06-26T10:30:00",
  "start_url": "https://example.com",
  "max_pages": 5,
  "pages_scraped": 3,
  "results": [
    {
      "url": "https://example.com",
      "title": "Example Domain",
      "depth": 0
    },
    {
      "url": "https://example.com/about",
      "title": "About Us",
      "depth": 1
    }
  ]
}
```

## Advanced Examples

### 1. Wait for Dynamic Content

For JavaScript-heavy sites, wait for specific elements to load:

```bash
curl -X POST http://localhost:8000/api/scrape \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com/dynamic",
    "format": "markdown",
    "wait_for_selector": ".content-loaded",
    "timeout": 45000
  }' | jq
```

### 2. Check Whitelist

View all whitelisted domains:

```bash
curl http://localhost:8000/api/whitelist | jq
```

Response:
```json
{
  "allowed_domains": [
    "example.com",
    "httpbin.org",
    "books.toscrape.com"
  ]
}
```

### 3. Health Checks

Check if all services are healthy:

```bash
# API Server
curl http://localhost:8000/health | jq

# Queue Service
curl http://localhost:8001/health | jq

# Scraper Engine
curl http://localhost:8002/health | jq
```

## Using Python

```python
import requests

# Add domain to whitelist
requests.post('http://localhost:8000/api/whitelist/add', json={
    'domain': 'example.com'
})

# Scrape a page
response = requests.post('http://localhost:8000/api/scrape', json={
    'url': 'https://example.com',
    'format': 'markdown',
    'screenshot': False
})

result = response.json()
print(f"Title: {result['title']}")
print(f"Content:\n{result['markdown'][:500]}...")
```

## Using JavaScript/Node.js

```javascript
const axios = require('axios');

async function scrapePage(url) {
  try {
    // Add to whitelist first
    const domain = new URL(url).hostname;
    await axios.post('http://localhost:8000/api/whitelist/add', {
      domain
    });

    // Scrape the page
    const response = await axios.post('http://localhost:8000/api/scrape', {
      url,
      format: 'markdown',
      screenshot: false
    });

    console.log('Title:', response.data.title);
    console.log('Content:', response.data.markdown);
    console.log('Links found:', response.data.links.length);
  } catch (error) {
    console.error('Error:', error.response?.data || error.message);
  }
}

scrapePage('https://example.com');
```

## Error Handling

### Domain Not Whitelisted
```bash
# Request
curl -X POST http://localhost:8000/api/scrape \
  -H "Content-Type: application/json" \
  -d '{"url": "https://notwhitelisted.com"}'

# Response (403)
{
  "detail": "Domain 'notwhitelisted.com' is not whitelisted. Add it via /api/whitelist/add"
}
```

### Blocked by robots.txt
```bash
# Response (403)
{
  "detail": "URL is disallowed by robots.txt"
}
```

### Rate Limited
```bash
# Response (429)
{
  "detail": "Rate limited. Please try again later."
}
```

## Testing Sites

These are safe sites to test with (already in default whitelist):

1. **httpbin.org** - HTTP testing service
   ```bash
   curl -X POST http://localhost:8000/api/scrape \
     -H "Content-Type: application/json" \
     -d '{"url": "https://httpbin.org/html"}'
   ```

2. **books.toscrape.com** - Practice scraping site
   ```bash
   curl -X POST http://localhost:8000/api/scrape \
     -H "Content-Type: application/json" \
     -d '{"url": "http://books.toscrape.com"}'
   ```

3. **example.com** - Simple test page
   ```bash
   curl -X POST http://localhost:8000/api/scrape \
     -H "Content-Type: application/json" \
     -d '{"url": "https://example.com"}'
   ```

## Rate Limiting Configuration

Edit `shared/config/rate-limits.json` to adjust delays:

```json
{
  "default_delay_ms": 1000,
  "per_domain": {
    "example.com": 2000,
    "slow-site.com": 5000
  }
}
```

Then restart the queue service for changes to take effect.

## Best Practices

1. **Always whitelist domains first** - Prevents accidental scraping of unauthorized sites
2. **Respect rate limits** - Don't set delays too low
3. **Check robots.txt** - The system does this automatically, but be aware
4. **Use appropriate timeouts** - Increase for slow sites
5. **Monitor job progress** - For large crawls, poll job status periodically
6. **Clean up old jobs** - Redis automatically expires jobs after 1 hour

## Troubleshooting

### "Connection refused" errors
- Ensure all services are running
- Check that ports 8000, 8001, 8002, and 6379 are available

### Screenshots not working
- Ensure Playwright browsers are installed: `cd scraper-engine && npx playwright install chromium`

### Slow scraping
- Check rate limit configuration
- Ensure adequate system resources (especially for Playwright)
- Consider reducing `max_concurrent_requests` in rate-limits.json
