#!/bin/bash
# Setup Script for FaceToHealth API

set -e

echo "=========================================="
echo "FaceToHealth API - Setup"
echo "=========================================="

# Get script directory and project root
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

cd "$PROJECT_ROOT"

# Check if uv is installed
if ! command -v uv &> /dev/null; then
    echo "Error: uv is not installed"
    echo ""
    echo "To install uv, visit: https://docs.astral.sh/uv/getting-started/installation/"
    echo ""
    echo "Installation options:"
    echo "  • macOS/Linux: Visit https://docs.astral.sh/uv/getting-started/installation/"
    echo "  • Windows: Visit https://docs.astral.sh/uv/getting-started/installation/"
    echo "  • pip: pip install uv"
    echo ""
    exit 1
fi

# Create virtual environment
if [ ! -d ".venv" ]; then
    echo "Creating virtual environment with uv..."
    uv venv
fi

# Activate and install dependencies
source .venv/bin/activate
echo "Installing API dependencies..."
uv pip install -r requirements.txt

# Create necessary directories
mkdir -p data uploads reports

echo ""
echo "=========================================="
echo "API Setup Complete!"
echo "=========================================="
echo ""
echo "Run API: ./util/run_api.sh"
echo "Test API: python util/test_api.py"
echo "Validate: python util/validate_paths.py"
