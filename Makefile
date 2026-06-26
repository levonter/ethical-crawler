.PHONY: help install start stop clean test docker-build docker-up docker-down

help: ## Show this help message
	@echo "Ethical Crawler MVP - Makefile Commands"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

install: ## Install all dependencies
	@echo "Installing dependencies..."
	@cd queue-service && go mod download
	@cd scraper-engine && npm install && npx playwright install chromium
	@cd api-server && python3 -m venv venv && . venv/bin/activate && pip install -r requirements.txt
	@test -f .env || cp .env.example .env
	@echo "✓ Installation complete!"

start-redis: ## Start Redis server
	@echo "Starting Redis..."
	@redis-server &

start-queue: ## Start Queue Service
	@echo "Starting Queue Service..."
	@cd queue-service && go run main.go

start-scraper: ## Start Scraper Engine
	@echo "Starting Scraper Engine..."
	@cd scraper-engine && npm start

start-api: ## Start API Server
	@echo "Starting API Server..."
	@cd api-server && . venv/bin/activate && uvicorn main:app --reload

docker-build: ## Build Docker images
	@echo "Building Docker images..."
	@docker-compose build

docker-up: ## Start all services with Docker Compose
	@echo "Starting services with Docker Compose..."
	@docker-compose up -d
	@echo "✓ Services started!"
	@echo "API: http://localhost:8000"
	@echo "API Docs: http://localhost:8000/docs"

docker-down: ## Stop all Docker services
	@echo "Stopping Docker services..."
	@docker-compose down

docker-logs: ## View Docker logs
	@docker-compose logs -f

clean: ## Clean build artifacts and caches
	@echo "Cleaning..."
	@rm -rf queue-service/queue-service
	@rm -rf scraper-engine/node_modules scraper-engine/dist
	@rm -rf api-server/venv api-server/__pycache__
	@rm -f dump.rdb
	@echo "✓ Cleaned!"

test: ## Run basic health checks
	@echo "Running health checks..."
	@curl -s http://localhost:8000/health | jq || echo "API Server not responding"
	@curl -s http://localhost:8001/health | jq || echo "Queue Service not responding"
	@curl -s http://localhost:8002/health | jq || echo "Scraper Engine not responding"

test-scrape: ## Test scraping example.com (must be whitelisted)
	@echo "Testing scrape of example.com..."
	@curl -X POST http://localhost:8000/api/scrape \
		-H "Content-Type: application/json" \
		-d '{"url": "https://example.com", "format": "markdown"}' | jq

add-domain: ## Add domain to whitelist (usage: make add-domain DOMAIN=example.com)
	@curl -X POST http://localhost:8000/api/whitelist/add \
		-H "Content-Type: application/json" \
		-d '{"domain": "$(DOMAIN)"}' | jq

list-whitelist: ## List whitelisted domains
	@curl -s http://localhost:8000/api/whitelist | jq

status: ## Check status of all services
	@echo "Service Status:"
	@echo ""
	@echo "API Server (8000):"
	@curl -s http://localhost:8000/health | jq '.status' 2>/dev/null || echo "  ❌ Not running"
	@echo ""
	@echo "Queue Service (8001):"
	@curl -s http://localhost:8001/health | jq '.status' 2>/dev/null || echo "  ❌ Not running"
	@echo ""
	@echo "Scraper Engine (8002):"
	@curl -s http://localhost:8002/health | jq '.status' 2>/dev/null || echo "  ❌ Not running"
