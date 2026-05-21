#!/bin/bash
# OCR Platform - Development Setup Script for Linux/macOS

set -e  # Exit on any error

echo "=========================================="
echo "OCR Platform - Development Setup"
echo "=========================================="

# Check Python
echo "Checking Python installation..."
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 not found. Please install Python 3.9+"
    exit 1
fi
PYTHON_VERSION=$(python3 --version | awk '{print $2}')
echo "✓ Python $PYTHON_VERSION found"

# Check Node.js
echo "Checking Node.js installation..."
if ! command -v node &> /dev/null; then
    echo "❌ Node.js not found. Please install Node.js 16+"
    exit 1
fi
NODE_VERSION=$(node --version)
echo "✓ Node.js $NODE_VERSION found"

# Create directories
echo "Creating directories..."
mkdir -p backend/storage/uploads backend/storage/models backend/logs backend/temp
mkdir -p frontend/public
echo "✓ Directories created"

# Setup backend
echo "Setting up backend..."
cd backend

if [ ! -d "venv" ]; then
    echo "Creating Python virtual environment..."
    python3 -m venv venv
fi

source venv/bin/activate
echo "✓ Virtual environment activated"

echo "Installing Python dependencies..."
pip install -r requirements.txt > /dev/null 2>&1
echo "✓ Python dependencies installed"

# Download models
echo "Downloading OCR models..."
python3 scripts/download_models.py
echo "✓ Models downloaded"

cd ..

# Setup frontend
echo "Setting up frontend..."
cd frontend

echo "Installing npm dependencies..."
npm install > /dev/null 2>&1
echo "✓ npm dependencies installed"

cd ..

# Create .env if not exists
if [ ! -f ".env" ]; then
    echo "Creating .env file..."
    cp .env.example .env
    echo "✓ .env file created (update with your configuration)"
fi

echo ""
echo "=========================================="
echo "✓ Setup completed successfully!"
echo "=========================================="
echo ""
echo "Next steps:"
echo "1. Update .env file with your configuration"
echo "2. Start backend: cd backend && source venv/bin/activate && python main.py"
echo "3. Start frontend: cd frontend && npm run dev"
echo "4. Open browser: http://localhost:3000"
echo ""
