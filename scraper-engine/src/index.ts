import express, { Request, Response } from 'express';
import { chromium, Browser, Page } from 'playwright';
import * as cheerio from 'cheerio';
import TurndownService from 'turndown';
import axios from 'axios';
import dotenv from 'dotenv';

dotenv.config({ path: '../.env' });

const app = express();
app.use(express.json());

let browser: Browser | null = null;
const turndownService = new TurndownService({
  headingStyle: 'atx',
  codeBlockStyle: 'fenced',
});

// User agent for ethical identification
const USER_AGENT = process.env.USER_AGENT ||
  'EthicalCrawler-MVP/1.0 (+https://github.com/ethical-crawler)';

const QUEUE_SERVICE_URL = process.env.QUEUE_SERVICE_URL || 'http://localhost:8001';

interface ScrapeRequest {
  url: string;
  format?: 'html' | 'markdown' | 'text';
  screenshot?: boolean;
  waitForSelector?: string;
  timeout?: number;
}

interface ScrapeResult {
  success: boolean;
  url: string;
  title?: string;
  content?: string;
  html?: string;
  markdown?: string;
  screenshot?: string;
  links?: string[];
  metadata?: {
    statusCode?: number;
    contentType?: string;
    loadTime?: number;
  };
  error?: string;
}

// Initialize browser on startup
async function initBrowser() {
  if (!browser) {
    console.log('Launching browser...');
    browser = await chromium.launch({
      headless: true,
      args: [
        '--no-sandbox',
        '--disable-setuid-sandbox',
        '--disable-dev-shm-usage',
        '--disable-accelerated-2d-canvas',
        '--disable-gpu',
      ],
    });
    console.log('Browser launched successfully');
  }
  return browser;
}

// Health check
app.get('/health', (req: Request, res: Response) => {
  res.json({
    status: 'healthy',
    service: 'scraper-engine',
    browserActive: browser !== null,
    timestamp: Date.now(),
  });
});

// Scrape endpoint
app.post('/scrape', async (req: Request, res: Response) => {
  const startTime = Date.now();
  const {
    url,
    format = 'markdown',
    screenshot = false,
    waitForSelector,
    timeout = 30000,
  }: ScrapeRequest = req.body;

  if (!url) {
    return res.status(400).json({
      success: false,
      error: 'URL is required',
    });
  }

  // Extract domain for rate limiting
  const domain = new URL(url).hostname;

  try {
    // Check whitelist
    const whitelistCheck = await axios.post(
      `${QUEUE_SERVICE_URL}/whitelist/check?domain=${domain}`
    );

    if (!whitelistCheck.data.allowed) {
      return res.status(403).json({
        success: false,
        error: `Domain ${domain} is not whitelisted`,
      });
    }

    // Check rate limit
    const rateLimitCheck = await axios.post(
      `${QUEUE_SERVICE_URL}/ratelimit/check?domain=${domain}`
    );

    if (!rateLimitCheck.data.allowed) {
      const waitMs = rateLimitCheck.data.wait_ms;
      return res.status(429).json({
        success: false,
        error: `Rate limited. Please wait ${waitMs}ms before retrying`,
        retryAfter: waitMs,
      });
    }

    // Perform scraping
    const result = await scrapePage(url, {
      format,
      screenshot,
      waitForSelector,
      timeout,
    });

    // Record this request for rate limiting
    await axios.post(
      `${QUEUE_SERVICE_URL}/ratelimit/record?domain=${domain}`
    );

    const loadTime = Date.now() - startTime;
    result.metadata = {
      ...result.metadata,
      loadTime,
    };

    res.json(result);
  } catch (error: any) {
    console.error('Scraping error:', error.message);
    res.status(500).json({
      success: false,
      error: error.message,
    });
  }
});

// Extract links from page
app.post('/extract-links', async (req: Request, res: Response) => {
  const { url } = req.body;

  if (!url) {
    return res.status(400).json({
      success: false,
      error: 'URL is required',
    });
  }

  try {
    const result = await scrapePage(url, { format: 'html' });
    const $ = cheerio.load(result.html || '');

    const links: string[] = [];
    $('a[href]').each((_, elem) => {
      const href = $(elem).attr('href');
      if (href) {
        try {
          const absoluteUrl = new URL(href, url).toString();
          if (!links.includes(absoluteUrl)) {
            links.push(absoluteUrl);
          }
        } catch (e) {
          // Invalid URL, skip
        }
      }
    });

    res.json({
      success: true,
      url,
      links,
      count: links.length,
    });
  } catch (error: any) {
    res.status(500).json({
      success: false,
      error: error.message,
    });
  }
});

// Core scraping function
async function scrapePage(
  url: string,
  options: Partial<ScrapeRequest>
): Promise<ScrapeResult> {
  const { format = 'markdown', screenshot = false, waitForSelector, timeout = 30000 } = options;

  const browser = await initBrowser();
  const context = await browser.newContext({
    userAgent: USER_AGENT,
    viewport: { width: 1920, height: 1080 },
  });

  let page: Page | null = null;

  try {
    page = await context.newPage();

    // Navigate to URL
    const response = await page.goto(url, {
      waitUntil: 'networkidle',
      timeout,
    });

    // Wait for specific selector if provided
    if (waitForSelector) {
      await page.waitForSelector(waitForSelector, { timeout: 10000 });
    }

    // Get page content
    const html = await page.content();
    const title = await page.title();

    // Extract links
    const links = await page.evaluate(() => {
      return Array.from(document.querySelectorAll('a[href]'))
        .map((a) => (a as HTMLAnchorElement).href)
        .filter((href, index, self) => self.indexOf(href) === index);
    });

    let content = html;
    let markdown: string | undefined;

    // Convert to desired format
    if (format === 'text') {
      content = await page.evaluate(() => document.body.innerText);
    } else if (format === 'markdown') {
      markdown = turndownService.turndown(html);
      content = markdown;
    }

    // Take screenshot if requested
    let screenshotBase64: string | undefined;
    if (screenshot) {
      const buffer = await page.screenshot({ fullPage: true });
      screenshotBase64 = buffer.toString('base64');
    }

    const result: ScrapeResult = {
      success: true,
      url,
      title,
      content: format === 'html' ? undefined : content,
      html: format === 'html' ? html : undefined,
      markdown: format === 'markdown' ? markdown : undefined,
      links,
      screenshot: screenshotBase64,
      metadata: {
        statusCode: response?.status(),
        contentType: response?.headers()['content-type'],
      },
    };

    return result;
  } catch (error: any) {
    throw new Error(`Failed to scrape ${url}: ${error.message}`);
  } finally {
    if (page) {
      await page.close();
    }
    await context.close();
  }
}

// Graceful shutdown
process.on('SIGINT', async () => {
  console.log('\nShutting down gracefully...');
  if (browser) {
    await browser.close();
  }
  process.exit(0);
});

// Start server
const PORT = process.env.PORT || 8002;

app.listen(PORT, async () => {
  console.log(`Scraper Engine listening on port ${PORT}`);
  await initBrowser();
  console.log('Ready to scrape!');
});
