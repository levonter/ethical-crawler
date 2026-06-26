# Queue Service (Go)

High-performance URL queue manager with rate limiting and domain whitelisting.

## Features

- **URL Queue**: Priority-based FIFO queue using Redis sorted sets
- **Rate Limiting**: Per-domain request throttling
- **Whitelist Validation**: Enforce allowed domains only
- **Fast Performance**: Built with Go and Fiber framework

## API Endpoints

### Queue Management

**Add to Queue**
```bash
POST /queue/add
{
  "url": "https://example.com/page",
  "priority": 5,
  "job_id": "job-123"
}
```

**Get Next from Queue**
```bash
GET /queue/next
```

### Rate Limiting

**Check Rate Limit**
```bash
POST /ratelimit/check?domain=example.com
```

**Record Request**
```bash
POST /ratelimit/record?domain=example.com
```

### Whitelist

**Check Whitelist**
```bash
POST /whitelist/check?domain=example.com
```

**Get Whitelist**
```bash
GET /whitelist
```

**Add to Whitelist**
```bash
POST /whitelist/add
{
  "domain": "newsite.com"
}
```

## Running Locally

```bash
# Install dependencies
go mod download

# Run the service
go run main.go
```

## Environment Variables

- `PORT` - Service port (default: 8001)
- `REDIS_URL` - Redis connection URL
