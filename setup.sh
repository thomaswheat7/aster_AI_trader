#!/bin/bash
# Setup script for Hybrid AI Trading System

echo "=== Hybrid AI Trading System - Setup ==="
echo ""

# Create virtual environment
echo "Creating virtual environment..."
python -m venv venv

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

# Initialize databases
echo "Initializing databases..."
python src/utils/init_databases.py

# Create .env if it doesn't exist
if [ ! -f .env ]; then
    echo "Creating .env file..."
    cp .env.example .env
    echo "⚠ Please edit .env and add your API keys"
else
    echo ".env file already exists"
fi

echo ""
echo "✓ Setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env and add your API keys"
echo "2. Run: python verify_apis.py"
echo "3. Start development!"
