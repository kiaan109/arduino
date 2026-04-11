#!/bin/bash
# NEXUS Setup Script
# Installs all dependencies and downloads the AI model

set -e

echo "=================================="
echo "  NEXUS Self-Learning AI Setup"
echo "=================================="

# Check Python version
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d. -f1)
PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d. -f2)

echo "Python version: $PYTHON_VERSION"

if [ "$PYTHON_MAJOR" -lt 3 ] || ([ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -lt 10 ]); then
    echo "ERROR: Python 3.10+ required (found $PYTHON_VERSION)"
    exit 1
fi

# Create virtual environment
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate venv
source venv/bin/activate

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip -q

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt -q

echo ""
echo "Checking Ollama..."

# Check if Ollama is installed
if ! command -v ollama &> /dev/null; then
    echo ""
    echo "Ollama not found. Installing..."
    echo ""

    OS=$(uname -s)
    if [ "$OS" = "Linux" ]; then
        curl -fsSL https://ollama.ai/install.sh | sh
    elif [ "$OS" = "Darwin" ]; then
        echo "On macOS, please install Ollama from: https://ollama.ai/download"
        echo "Then run this script again."
        exit 1
    else
        echo "Please install Ollama from: https://ollama.ai"
        exit 1
    fi
fi

# Start Ollama server if not running
if ! curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    echo "Starting Ollama server..."
    ollama serve &
    sleep 3
fi

# Pull default model
MODEL=${1:-"llama3.2"}
echo "Pulling model: $MODEL"
echo "(This may take a few minutes on first run...)"
ollama pull $MODEL

# Create data directories
mkdir -p data/{memories,knowledge,experiences,skills}

echo ""
echo "=================================="
echo "  NEXUS Setup Complete!"
echo "=================================="
echo ""
echo "To start NEXUS:"
echo "  source venv/bin/activate"
echo "  python main.py"
echo ""
echo "Other options:"
echo "  python main.py --model mistral     # Use Mistral"
echo "  python main.py --chat 'Hello!'     # Quick chat"
echo "  python main.py --help              # All options"
echo ""
