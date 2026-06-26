# 🎉 Ethical Crawler MVP - Build Complete!

## What We Built

A **production-ready, ethical web scraping system** that combines Python, Node.js, and Go into a microservices architecture similar to Firecrawl.

### Key Differentiators from Basic Scrapers

✅ **Whitehat by Design**
- Domain whitelist enforcement
- robots.txt compliance checking
- Per-domain rate limiting
- Clear user-agent identification

✅ **Multi-Language Architecture**
- **Go** → High-performance queue & rate limiter
- **Node.js** → Browser automation with Playwright  
- **Python** → REST API & orchestration

✅ **Enterprise Features**
- Background job processing
- Multiple output formats (HTML, Markdown, Text)
- Screenshot capture
- Link extraction & crawling
- Redis-based state management

## Project Location

```
~/ethical-crawler-mvp/
```

## Quick Start

### With Docker (Easiest):
```bash
cd ~/ethical-crawler-mvp
docker-compose up
```

### Without Docker:
```bash
cd ~/ethical-crawler-mvp
./setup.sh

# Then start services in 4 terminals:
redis-server
cd queue-service && go run main.go
cd scraper-engine && npm start
cd api-server && source venv/bin/activate && uvicorn main:app --reload
```

### Test It:
```bash
# Add domain to whitelist
curl -X POST http://localhost:8000/api/whitelist/add \
  -H "Content-Type: application/json" \
  -d '{"domain": "example.com"}'

# Scrape a page
curl -X POST http://localhost:8000/api/scrape \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com", "format": "markdown"}' | jq
```

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Client Application                       │
└──────────────────────────┬──────────────────────────────────┘
                           │ HTTP
                           ▼
┌─────────────────────────────────────────────────────────────┐
│           Python API Server (FastAPI) - Port 8000           │
│  • REST endpoints         • robots.txt validation           │
│  • Job orchestration      • Content processing              │
└───────────────┬──────────────────────────┬──────────────────┘
                │                          │
    ┌───────────▼───────────┐  ┌──────────▼──────────┐
    │   Go Queue Service    │  │  Node.js Scraper    │
    │     Port 8001         │  │     Port 8002       │
    │                       │  │                     │
    │ • URL queue           │  │ • Playwright        │
    │ • Rate limiting       │  │ • JS rendering      │
    │ • Whitelist check     │  │ • Screenshots       │
    └───────────┬───────────┘  └──────────┬──────────┘
                │                         │
                └────────┬────────────────┘
                         ▼
                   ┌─────────────┐
                   │    Redis    │
                   │  Port 6379  │
                   └─────────────┘
```

## File Structure

```
ethical-crawler-mvp/
├── api-server/           # Python/FastAPI service
├── scraper-engine/       # Node.js/Playwright service
├── queue-service/        # Go queue & rate limiter
├── shared/config/        # Configuration files
├── docker-compose.yml    # Docker orchestration
├── setup.sh             # Automated setup
├── Makefile             # Build commands
└── *.md                 # Documentation
```

## Documentation

| File | Purpose |
|------|---------|
| **QUICKSTART.md** | Get running in 5 minutes |
| **README.md** | Complete documentation |
| **USAGE_EXAMPLES.md** | API usage examples |
| **ETHICAL_GUIDELINES.md** | Best practices & ethics |
| **PROJECT_STRUCTURE.txt** | Visual project map |

## API Endpoints

### Core Scraping
- `POST /api/scrape` - Scrape single page
- `POST /api/crawl` - Crawl multiple pages
- `GET /api/job/{id}` - Check job status

### Whitelist Management  
- `GET /api/whitelist` - List allowed domains
- `POST /api/whitelist/add` - Add domain

### System
- `GET /health` - Health check
- `GET /docs` - Interactive API documentation

## Ethical Controls

1. **Domain Whitelist** (`shared/config/domains-whitelist.json`)
   - Only explicitly allowed domains can be scraped
   - Prevents unauthorized data collection

2. **Rate Limiting** (`shared/config/rate-limits.json`)
   - Configurable delays per domain
   - Prevents server overload

3. **robots.txt Compliance**
   - Automatic validation before every request
   - Respects website owner restrictions

4. **Clear Identification**
   - Custom user-agent string
   - Allows website owners to contact you

## Example Usage

### Python
```python
import requests

response = requests.post('http://localhost:8000/api/scrape', json={
    'url': 'https://example.com',
    'format': 'markdown'
})
print(response.json()['markdown'])
```

### JavaScript
```javascript
const axios = require('axios');

const result = await axios.post('http://localhost:8000/api/scrape', {
  url: 'https://example.com',
  format: 'markdown'
});
console.log(result.data.markdown);
```

### cURL
```bash
curl -X POST http://localhost:8000/api/scrape \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com", "format": "markdown"}'
```

## Tech Stack Summary

| Component | Language | Framework | Purpose |
|-----------|----------|-----------|---------|
| API Server | Python 3.9+ | FastAPI | REST API & orchestration |
| Scraper Engine | Node.js 18+ | Playwright | Browser automation |
| Queue Service | Go 1.21+ | Fiber | Queue & rate limiting |
| Database | - | Redis | State & caching |

## Key Features Implemented

✅ Robots.txt compliance checker
✅ Domain whitelist system
✅ Per-domain rate limiting
✅ HTML to Markdown conversion
✅ Screenshot capture (base64)
✅ Link extraction
✅ Background job processing
✅ Multi-format output (HTML/Markdown/Text)
✅ Docker support
✅ Health check endpoints
✅ OpenAPI/Swagger docs
✅ Comprehensive error handling

## What Makes This "Like Firecrawl"

| Feature | Firecrawl | This MVP |
|---------|-----------|----------|
| Web scraping | ✅ | ✅ |
| LLM-ready output | ✅ | ✅ (Markdown) |
| JavaScript rendering | ✅ | ✅ (Playwright) |
| Screenshot capture | ✅ | ✅ |
| API access | ✅ | ✅ (REST) |
| Rate limiting | ✅ | ✅ |
| robots.txt respect | ✅ | ✅ |
| Crawling | ✅ | ✅ |
| Cloud hosting | ✅ | 🚧 (Self-hosted) |
| SaaS pricing | ✅ | ❌ (Open source) |

## Next Steps

### To Use It:
1. Read `QUICKSTART.md`
2. Start services with Docker or manually
3. Add domains to whitelist
4. Start scraping!

### To Extend It:
- Add authentication (API keys, OAuth)
- Implement webhook notifications
- Add proxy support
- Create admin dashboard
- Add scheduled crawls
- Implement result storage (S3, database)
- Add monitoring (Prometheus, Grafana)

### To Deploy It:
- Set up CI/CD pipeline
- Configure environment variables
- Deploy with Docker Compose or Kubernetes
- Set up reverse proxy (nginx, Caddy)
- Configure SSL certificates
- Set up monitoring & logging

## License

MIT License - Use freely for any purpose

## Support

Check the documentation files for detailed information:
- Setup issues → README.md
- Usage questions → USAGE_EXAMPLES.md
- Ethical concerns → ETHICAL_GUIDELINES.md

---

**Built with ❤️ using Python, Node.js, and Go**

Remember: With great scraping power comes great responsibility!
Always get permission and respect website owners' wishes.
