# Ethical Crawler MVP

A whitehat web scraping system built with Python, Node.js, and Go that respects robots.txt, implements rate limiting, and requires domain whitelisting.

## Architecture

```
┌─────────────────┐
│  Python API     │  FastAPI REST API, job orchestration
│  (Port 8000)    │  robots.txt compliance, content processing
└────────┬────────┘
         │
         ├──────────────┐
         │              │
┌────────▼────────┐ ┌──▼──────────────┐
│  Go Queue       │ │  Node.js        │
│  Service        │ │  Scraper        │
│  (Port 8001)    │ │  (Port 8002)    │
│                 │ │                 │
│  - URL queue    │ │  - Playwright   │
│  - Rate limiter │ │  - JS render    │
│  - Whitelist    │ │  - Screenshots  │
└─────────────────┘ └─────────────────┘
         │                    │
         └──────┬─────────────┘
                │
         ┌──────▼──────┐
         │   Redis     │  Shared state & caching
         └─────────────┘
```

## Components

### 1. API Server (Python/FastAPI)
- REST API endpoints
- Job management
- HTML → Markdown conversion
- Robots.txt validation
- Content extraction

### 2. Scraper Engine (Node.js/TypeScript)
- Playwright-based browser automation
- JavaScript rendering for SPAs
- Screenshot capture
- HTML extraction

### 3. Queue Service (Go)
- High-performance URL queue (FIFO with priority)
- Per-domain rate limiting
- Domain whitelist enforcement
- Request throttling

## Ethical Scraping Features

- **Robots.txt Compliance**: Checks and respects robots.txt rules
- **Rate Limiting**: Configurable delays between requests per domain
- **Domain Whitelist**: Only scrape explicitly allowed domains
- **User-Agent**: Clear identification as a crawler
- **Respect for Resources**: Polite crawling with reasonable concurrency

## Quick Start

### Prerequisites
- Python 3.9+
- Node.js 18+
- Go 1.21+
- Redis
- Docker (optional)

### Installation

```bash
# Install dependencies for each service
cd api-server && pip install -r requirements.txt
cd ../scraper-engine && npm install
cd ../queue-service && go mod download
```

### Configuration

Create `shared/config/domains-whitelist.json`:
```json
{
  "allowed_domains": [
    "example.com",
    "httpbin.org",
    "your-domain.com"
  ]
}
```

### Running Services

```bash
# Terminal 1: Start Redis
redis-server

# Terminal 2: Start Queue Service
cd queue-service && go run main.go

# Terminal 3: Start Scraper Engine
cd scraper-engine && npm start

# Terminal 4: Start API Server
cd api-server && uvicorn main:app --reload
```

### Using the API

```bash
# Scrape a single page
curl -X POST http://localhost:8000/api/scrape \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com",
    "format": "markdown"
  }'

# Crawl multiple pages
curl -X POST http://localhost:8000/api/crawl \
  -H "Content-Type: application/json" \
  -d '{
    "start_url": "https://example.com",
    "max_pages": 10,
    "same_domain_only": true
  }'
```

## API Endpoints

- `POST /api/scrape` - Scrape a single URL
- `POST /api/crawl` - Crawl multiple pages from a starting URL
- `GET /api/job/{job_id}` - Get job status
- `POST /api/whitelist/add` - Add domain to whitelist (admin)
- `GET /api/whitelist` - List whitelisted domains

## Configuration

### Rate Limiting
Edit `shared/config/rate-limits.json`:
```json
{
  "default_delay_ms": 1000,
  "per_domain": {
    "example.com": 2000
  }
}
```

### Environment Variables
- `REDIS_URL` - Redis connection string (default: localhost:6379)
- `API_PORT` - API server port (default: 8000)
- `QUEUE_PORT` - Queue service port (default: 8001)
- `SCRAPER_PORT` - Scraper engine port (default: 8002)

## License

MIT

## Disclaimer

This tool is designed for ethical web scraping only. Users must:
- Obtain permission before scraping websites
- Respect robots.txt and terms of service
- Use reasonable rate limiting
- Not overload target servers
- Comply with applicable laws and regulations
