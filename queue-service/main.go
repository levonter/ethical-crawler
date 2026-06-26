package main

import (
	"context"
	"encoding/json"
	"log"
	"os"
	"time"

	"github.com/go-redis/redis/v8"
	"github.com/gofiber/fiber/v2"
	"github.com/gofiber/fiber/v2/middleware/cors"
	"github.com/gofiber/fiber/v2/middleware/logger"
	"github.com/joho/godotenv"
)

var (
	rdb *redis.Client
	ctx = context.Background()
)

type QueueRequest struct {
	URL      string `json:"url"`
	Priority int    `json:"priority"` // Higher = more priority
	JobID    string `json:"job_id"`
}

type RateLimitCheck struct {
	Domain  string `json:"domain"`
	Allowed bool   `json:"allowed"`
	WaitMs  int64  `json:"wait_ms"`
}

type WhitelistConfig struct {
	AllowedDomains []string `json:"allowed_domains"`
}

type RateLimitConfig struct {
	DefaultDelayMs         int            `json:"default_delay_ms"`
	PerDomain              map[string]int `json:"per_domain"`
	MaxConcurrentRequests  int            `json:"max_concurrent_requests"`
	RespectRetryAfter      bool           `json:"respect_retry_after"`
}

func main() {
	// Load environment variables
	godotenv.Load("../.env")

	// Initialize Redis
	redisURL := getEnv("REDIS_URL", "redis://localhost:6379")
	opt, err := redis.ParseURL(redisURL)
	if err != nil {
		log.Fatal("Invalid REDIS_URL:", err)
	}

	rdb = redis.NewClient(opt)

	// Test Redis connection
	if err := rdb.Ping(ctx).Err(); err != nil {
		log.Fatal("Could not connect to Redis:", err)
	}
	log.Println("Connected to Redis successfully")

	// Initialize Fiber app
	app := fiber.New(fiber.Config{
		AppName: "Ethical Crawler - Queue Service",
	})

	// Middleware
	app.Use(cors.New())
	app.Use(logger.New())

	// Routes
	app.Get("/health", healthCheck)
	app.Post("/queue/add", addToQueue)
	app.Get("/queue/next", getNextFromQueue)
	app.Post("/ratelimit/check", checkRateLimit)
	app.Post("/ratelimit/record", recordRequest)
	app.Post("/whitelist/check", checkWhitelist)
	app.Get("/whitelist", getWhitelist)
	app.Post("/whitelist/add", addToWhitelist)

	// Start server
	port := getEnv("PORT", "8001")
	log.Printf("Queue Service starting on port %s\n", port)
	log.Fatal(app.Listen(":" + port))
}

func healthCheck(c *fiber.Ctx) error {
	return c.JSON(fiber.Map{
		"status": "healthy",
		"service": "queue-service",
		"timestamp": time.Now().Unix(),
	})
}

func addToQueue(c *fiber.Ctx) error {
	var req QueueRequest
	if err := c.BodyParser(&req); err != nil {
		return c.Status(400).JSON(fiber.Map{"error": "Invalid request"})
	}

	if req.URL == "" {
		return c.Status(400).JSON(fiber.Map{"error": "URL is required"})
	}

	// Use priority score for sorted set (higher priority = higher score)
	score := float64(time.Now().Unix())
	if req.Priority > 0 {
		score += float64(req.Priority * 1000000) // Priority boost
	}

	data, _ := json.Marshal(req)

	err := rdb.ZAdd(ctx, "crawler:queue", &redis.Z{
		Score:  score,
		Member: string(data),
	}).Err()

	if err != nil {
		return c.Status(500).JSON(fiber.Map{"error": "Failed to add to queue"})
	}

	queueSize, _ := rdb.ZCard(ctx, "crawler:queue").Result()

	return c.JSON(fiber.Map{
		"success": true,
		"queue_size": queueSize,
		"url": req.URL,
	})
}

func getNextFromQueue(c *fiber.Ctx) error {
	// Get highest priority item (highest score) and remove it
	result, err := rdb.ZPopMax(ctx, "crawler:queue").Result()

	if err != nil || len(result) == 0 {
		return c.Status(404).JSON(fiber.Map{"error": "Queue is empty"})
	}

	var req QueueRequest
	if err := json.Unmarshal([]byte(result[0].Member.(string)), &req); err != nil {
		return c.Status(500).JSON(fiber.Map{"error": "Failed to parse queue item"})
	}

	return c.JSON(req)
}

func checkRateLimit(c *fiber.Ctx) error {
	domain := c.Query("domain")
	if domain == "" {
		return c.Status(400).JSON(fiber.Map{"error": "Domain is required"})
	}

	// Load rate limit config
	config := loadRateLimitConfig()
	delay := config.DefaultDelayMs

	if domainDelay, exists := config.PerDomain[domain]; exists {
		delay = domainDelay
	}

	// Check last request time for this domain
	key := "ratelimit:" + domain
	lastRequestStr, err := rdb.Get(ctx, key).Result()

	if err == redis.Nil {
		// No previous request, allowed
		return c.JSON(RateLimitCheck{
			Domain:  domain,
			Allowed: true,
			WaitMs:  0,
		})
	}

	if err != nil {
		return c.Status(500).JSON(fiber.Map{"error": "Failed to check rate limit"})
	}

	lastRequest, _ := time.Parse(time.RFC3339, lastRequestStr)
	elapsed := time.Since(lastRequest).Milliseconds()

	if elapsed < int64(delay) {
		// Must wait
		waitMs := int64(delay) - elapsed
		return c.JSON(RateLimitCheck{
			Domain:  domain,
			Allowed: false,
			WaitMs:  waitMs,
		})
	}

	return c.JSON(RateLimitCheck{
		Domain:  domain,
		Allowed: true,
		WaitMs:  0,
	})
}

func recordRequest(c *fiber.Ctx) error {
	domain := c.Query("domain")
	if domain == "" {
		return c.Status(400).JSON(fiber.Map{"error": "Domain is required"})
	}

	key := "ratelimit:" + domain
	now := time.Now().Format(time.RFC3339)

	// Store with expiration of 1 hour
	err := rdb.Set(ctx, key, now, time.Hour).Err()
	if err != nil {
		return c.Status(500).JSON(fiber.Map{"error": "Failed to record request"})
	}

	return c.JSON(fiber.Map{
		"success": true,
		"domain": domain,
		"timestamp": now,
	})
}

func checkWhitelist(c *fiber.Ctx) error {
	domain := c.Query("domain")
	if domain == "" {
		return c.Status(400).JSON(fiber.Map{"error": "Domain is required"})
	}

	whitelist := loadWhitelist()
	allowed := contains(whitelist.AllowedDomains, domain)

	return c.JSON(fiber.Map{
		"domain": domain,
		"allowed": allowed,
	})
}

func getWhitelist(c *fiber.Ctx) error {
	whitelist := loadWhitelist()
	return c.JSON(whitelist)
}

func addToWhitelist(c *fiber.Ctx) error {
	var req struct {
		Domain string `json:"domain"`
	}

	if err := c.BodyParser(&req); err != nil {
		return c.Status(400).JSON(fiber.Map{"error": "Invalid request"})
	}

	if req.Domain == "" {
		return c.Status(400).JSON(fiber.Map{"error": "Domain is required"})
	}

	whitelist := loadWhitelist()

	if !contains(whitelist.AllowedDomains, req.Domain) {
		whitelist.AllowedDomains = append(whitelist.AllowedDomains, req.Domain)

		// Save back to file
		data, _ := json.MarshalIndent(whitelist, "", "  ")
		os.WriteFile("../shared/config/domains-whitelist.json", data, 0644)
	}

	return c.JSON(fiber.Map{
		"success": true,
		"domain": req.Domain,
	})
}

// Helper functions

func loadWhitelist() WhitelistConfig {
	var config WhitelistConfig
	data, err := os.ReadFile("../shared/config/domains-whitelist.json")
	if err != nil {
		log.Println("Warning: Could not load whitelist config:", err)
		return WhitelistConfig{AllowedDomains: []string{}}
	}
	json.Unmarshal(data, &config)
	return config
}

func loadRateLimitConfig() RateLimitConfig {
	var config RateLimitConfig
	data, err := os.ReadFile("../shared/config/rate-limits.json")
	if err != nil {
		log.Println("Warning: Could not load rate limit config:", err)
		return RateLimitConfig{
			DefaultDelayMs: 1000,
			PerDomain: make(map[string]int),
		}
	}
	json.Unmarshal(data, &config)
	return config
}

func contains(slice []string, item string) bool {
	for _, s := range slice {
		if s == item {
			return true
		}
	}
	return false
}

func getEnv(key, defaultValue string) string {
	if value := os.Getenv(key); value != "" {
		return value
	}
	return defaultValue
}
