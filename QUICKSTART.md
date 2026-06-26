# Quick Start Guide

Get the Ethical Crawler MVP up and running in 5 minutes!

## Option 1: Docker (Recommended)

### Prerequisites
- Docker and Docker Compose installed
- 4GB+ RAM available

### Steps

1. **Clone/Navigate to the project**
   ```bash
   cd ethical-crawler-mvp
   ```

2. **Start all services**
   ```bash
   docker-compose up
   ```

3. **Verify services are running**
   ```bash
   # In a new terminal
   curl http://localhost:8000/health
   ```

4. **Add a test domain to whitelist**
   ```bash
   curl -X POST http://localhost:8000/api/whitelist/add \
     -H "Content-Type: application/json" \
     -d '{"domain": "example.com"}'
   ```

5. **Scrape your first page!**
   ```bash
   curl -X POST http://localhost:8000/api/scrape \
     -H "Content-Type: application/json" \
     -d '{
       "url": "https://example.com",
       "format": "markdown"
     }' | jq
   ```

**Done!** 🎉

View API documentation at: http://localhost:8000/docs

---

## Option 2: Manual Setup

### Prerequisites
- Go 1.21+
- Node.js 18+
- Python 3.9+
- Redis

### Steps

1. **Run the setup script**
   ```bash
   chmod +x setup.sh
   ./setup.sh
   ```

2. **Start Redis** (Terminal 1)
   ```bash
   redis-server
   ```

3. **Start Queue Service** (Terminal 2)
   ```bash
   cd queue-service
   go run main.go
   ```

4. **Start Scraper Engine** (Terminal 3)
   ```bash
   cd scraper-engine
   npm start
   ```

5. **Start API Server** (Terminal 4)
   ```bash
   cd api-server
   source venv/bin/activate  # Windows: venv\Scripts\activate
   uvicorn main:app --reload
   ```

6. **Test it works**
   ```bash
   curl http://localhost:8000/health
   ```

---

## Option 3: Using Makefile

```bash
# Install dependencies
make install

# Start with Docker
make docker-up

# Or check individual commands
make help
```

---

## First Scrape Tutorial

### 1. Check Services
```bash
curl http://localhost:8000/health
curl http://localhost:8001/health
curl http://localhost:8002/health
```

All should return `"status": "healthy"`

### 2. View Current Whitelist
```bash
curl http://localhost:8000/api/whitelist | jq
```

Default domains:
- example.com
- httpbin.org
- jsonplaceholder.typicode.com
- books.toscrape.com

### 3. Scrape a Safe Test Site

**HTML Format:**
```bash
curl -X POST http://localhost:8000/api/scrape \
  -H "Content-Type: application/json" \
  -d '{"url": "https://httpbin.org/html", "format": "html"}' | jq
```

**Markdown Format:**
```bash
curl -X POST http://localhost:8000/api/scrape \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com", "format": "markdown"}' | jq
```

**Plain Text:**
```bash
curl -X POST http://localhost:8000/api/scrape \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com", "format": "text"}' | jq
```

### 4. Try a Crawl Job

Start crawling:
```bash
curl -X POST http://localhost:8000/api/crawl \
  -H "Content-Type: application/json" \
  -d '{
    "start_url": "http://books.toscrape.com",
    "max_pages": 5,
    "max_depth": 2
  }' | jq
```

You'll get a `job_id`. Check progress:
```bash
curl http://localhost:8000/api/job/YOUR_JOB_ID | jq
```

---

## Common Issues

### "Domain not whitelisted"
**Solution:** Add the domain first:
```bash
curl -X POST http://localhost:8000/api/whitelist/add \
  -H "Content-Type: application/json" \
  -d '{"domain": "yoursite.com"}'
```

### "Connection refused"
**Solution:** Ensure all services are running:
```bash
# Check what's running
lsof -i :8000  # API Server
lsof -i :8001  # Queue Service
lsof -i :8002  # Scraper Engine
lsof -i :6379  # Redis
```

### "Rate limited"
**Solution:** Wait for the delay period or adjust rate limits in `shared/config/rate-limits.json`

### Scraper won't start
**Solution:** Install Playwright browsers:
```bash
cd scraper-engine
npx playwright install chromium
```

---

## Next Steps

1. **Read the full documentation**
   - `README.md` - Complete overview
   - `USAGE_EXAMPLES.md` - More examples
   - `ETHICAL_GUIDELINES.md` - Best practices

2. **Customize configuration**
   - Add your domains to `shared/config/domains-whitelist.json`
   - Adjust rate limits in `shared/config/rate-limits.json`
   - Update `.env` with your settings

3. **Integrate with your app**
   - See `USAGE_EXAMPLES.md` for Python and JavaScript examples
   - Use the FastAPI docs at http://localhost:8000/docs

4. **Deploy to production**
   - Use Docker Compose for easy deployment
   - Set up environment variables
   - Configure reverse proxy (nginx/caddy)
   - Enable authentication if needed

---

## API Quick Reference

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/scrape` | POST | Scrape single page |
| `/api/crawl` | POST | Crawl multiple pages |
| `/api/job/{id}` | GET | Check job status |
| `/api/whitelist` | GET | List whitelisted domains |
| `/api/whitelist/add` | POST | Add domain to whitelist |
| `/health` | GET | Health check |
| `/docs` | GET | Interactive API docs |

---

## Support

- **Issues:** Check the troubleshooting section in README.md
- **Examples:** See USAGE_EXAMPLES.md
- **Ethics:** Read ETHICAL_GUIDELINES.md

---

**Happy (ethical) scraping!** 🚀
