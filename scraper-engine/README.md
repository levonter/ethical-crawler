# Scraper Engine (Node.js/TypeScript)

Browser-based scraping engine using Playwright for JavaScript rendering and content extraction.

## Features

- **Playwright Browser Automation**: Handles SPAs and dynamic content
- **Multiple Output Formats**: HTML, Markdown, or plain text
- **Screenshot Capture**: Optional full-page screenshots
- **Link Extraction**: Automatically extracts all links from pages
- **Ethical Controls**: Integrates with queue service for rate limiting and whitelisting

## API Endpoints

### Scrape a Page

```bash
POST /scrape
{
  "url": "https://example.com",
  "format": "markdown",
  "screenshot": false,
  "waitForSelector": ".main-content",
  "timeout": 30000
}
```

**Response:**
```json
{
  "success": true,
  "url": "https://example.com",
  "title": "Page Title",
  "markdown": "# Page Title\n\nContent...",
  "links": ["https://example.com/page1", "..."],
  "metadata": {
    "statusCode": 200,
    "contentType": "text/html",
    "loadTime": 1234
  }
}
```

### Extract Links

```bash
POST /extract-links
{
  "url": "https://example.com"
}
```

## Running Locally

```bash
# Install dependencies
npm install

# Install Playwright browsers
npx playwright install chromium

# Run in development mode
npm run dev

# Build and run
npm run build
npm start
```

## Environment Variables

- `PORT` - Service port (default: 8002)
- `QUEUE_SERVICE_URL` - URL of the queue service
- `USER_AGENT` - Custom user agent string
