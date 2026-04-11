#!/bin/bash
# NEXUS Setup Script
# Installs all dependencies and downloads the AI model

set -e

echo "=================================================="
echo "  NEXUS — Self-Learning Autonomous AI Setup"
echo "=================================================="
echo ""

# Check Python
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d. -f1)
PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d. -f2)
echo "Python: $PYTHON_VERSION"

if [ "$PYTHON_MAJOR" -lt 3 ] || ([ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -lt 10 ]); then
    echo "ERROR: Python 3.10+ required (found $PYTHON_VERSION)"
    exit 1
fi

# Virtual environment
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi
source venv/bin/activate
echo "Virtualenv: active"

# Install Python dependencies
echo ""
echo "Installing Python packages..."
pip install --upgrade pip -q
pip install -r requirements.txt -q
echo "Packages: installed"

# Ollama
echo ""
echo "Checking Ollama..."
if ! command -v ollama &> /dev/null; then
    echo "Installing Ollama..."
    OS=$(uname -s)
    if [ "$OS" = "Linux" ]; then
        curl -fsSL https://ollama.ai/install.sh | sh
    elif [ "$OS" = "Darwin" ]; then
        echo "macOS: Download Ollama from https://ollama.ai/download and rerun this script."
        exit 1
    else
        echo "Install Ollama from https://ollama.ai then rerun."
        exit 1
    fi
fi
echo "Ollama: installed"

# Start Ollama if not running
if ! curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    echo "Starting Ollama server..."
    ollama serve &> data/ollama.log &
    sleep 4
fi
echo "Ollama server: running"

# Pull model
MODEL=${1:-"llama3.2"}
echo ""
echo "Pulling model: $MODEL"
echo "(First run may take a few minutes...)"
ollama pull $MODEL
echo "Model: ready"

# Create data directories
mkdir -p data/{memories,knowledge,experiences,skills}
chmod +x daemon.py main.py 2>/dev/null || true

echo ""
echo "=================================================="
echo "  Setup Complete!"
echo "=================================================="
echo ""
echo "  Chat mode:       python main.py"
echo "  Chat + voice:    python main.py --voice"
echo "  Chat + auto:     python main.py --autonomous"
echo "  Daemon (24/7):   python daemon.py"
echo "  Daemon + voice:  python daemon.py --voice"
echo "  Different model: python main.py --model mistral"
echo ""
echo "  Type /help once running for all commands."
echo ""
