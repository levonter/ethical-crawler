#!/bin/bash

echo "======================================"
echo "Ethical Crawler MVP - Setup Script"
echo "======================================"
echo ""

# Check prerequisites
echo "Checking prerequisites..."

# Check Go
if ! command -v go &> /dev/null; then
    echo "❌ Go is not installed. Please install Go 1.21+"
    exit 1
fi
echo "✓ Go $(go version | awk '{print $3}')"

# Check Node.js
if ! command -v node &> /dev/null; then
    echo "❌ Node.js is not installed. Please install Node.js 18+"
    exit 1
fi
echo "✓ Node.js $(node --version)"

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python is not installed. Please install Python 3.9+"
    exit 1
fi
echo "✓ Python $(python3 --version | awk '{print $2}')"

# Check Redis
if ! command -v redis-server &> /dev/null; then
    echo "⚠️  Redis is not installed. Please install Redis or use Docker"
    echo "   macOS: brew install redis"
    echo "   Ubuntu: sudo apt-get install redis-server"
    echo ""
fi

echo ""
echo "======================================"
echo "Installing Dependencies"
echo "======================================"
echo ""

# Queue Service (Go)
echo "📦 Installing Queue Service dependencies..."
cd queue-service
go mod download
cd ..
echo "✓ Queue Service ready"
echo ""

# Scraper Engine (Node.js)
echo "📦 Installing Scraper Engine dependencies..."
cd scraper-engine
npm install
echo "Installing Playwright browsers..."
npx playwright install chromium
cd ..
echo "✓ Scraper Engine ready"
echo ""

# API Server (Python)
echo "📦 Installing API Server dependencies..."
cd api-server
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
deactivate
cd ..
echo "✓ API Server ready"
echo ""

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "📝 Creating .env file..."
    cp .env.example .env
    echo "✓ .env file created. Please review and update if needed."
else
    echo "✓ .env file already exists"
fi

echo ""
echo "======================================"
echo "Setup Complete!"
echo "======================================"
echo ""
echo "To start the services:"
echo ""
echo "Option 1: Using Docker Compose (recommended)"
echo "  docker-compose up"
echo ""
echo "Option 2: Manually (requires 4 terminals)"
echo "  Terminal 1: redis-server"
echo "  Terminal 2: cd queue-service && go run main.go"
echo "  Terminal 3: cd scraper-engine && npm start"
echo "  Terminal 4: cd api-server && source venv/bin/activate && uvicorn main:app --reload"
echo ""
echo "API will be available at: http://localhost:8000"
echo "API documentation at: http://localhost:8000/docs"
echo ""
