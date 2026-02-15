#!/bin/bash

# Local Testing Script for Video Processor
# Run this before deploying to Render to test locally

echo "🧪 Video Processor - Local Testing"
echo "=================================="
echo ""

# Check if Python 3 is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed"
    echo "Install from: https://www.python.org/downloads/"
    exit 1
fi
echo "✅ Python 3 found"

# Check if FFmpeg is installed
if ! command -v ffmpeg &> /dev/null; then
    echo "❌ FFmpeg is not installed"
    echo "Install with: brew install ffmpeg"
    exit 1
fi
echo "✅ FFmpeg found"

# Check if credentials.json exists
if [ ! -f "credentials.json" ]; then
    echo "❌ credentials.json not found"
    echo "Download from Google Cloud Console and place in this directory"
    exit 1
fi
echo "✅ credentials.json found"

# Create virtual environment
if [ ! -d "venv" ]; then
    echo ""
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "🔄 Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "📥 Installing dependencies..."
pip install -q -r requirements.txt

# Check if installation was successful
if [ $? -ne 0 ]; then
    echo "❌ Failed to install dependencies"
    exit 1
fi
echo "✅ Dependencies installed"

echo ""
echo "=================================="
echo "✅ All checks passed!"
echo "=================================="
echo ""
echo "To start the local server:"
echo "  1. source venv/bin/activate"
echo "  2. python app.py"
echo ""
echo "Then visit: http://localhost:5000"
echo ""
echo "For local testing, update credentials.json redirect URI to:"
echo "  http://localhost:5000/auth/callback"
echo ""
echo "Press Ctrl+C to stop the server when done"
echo ""

# Ask if they want to start the server now
read -p "Start the server now? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo ""
    echo "🚀 Starting server on http://localhost:5000"
    echo "=================================="
    python app.py
fi
