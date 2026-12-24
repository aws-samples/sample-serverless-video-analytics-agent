#!/bin/bash
# Run Backend API Server

set -e

echo "=========================================="
echo "FaceToHealth - Backend API"
echo "=========================================="

# Get script directory and project root
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

cd "$PROJECT_ROOT"

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    echo "Error: Virtual environment not found"
    echo "Please run: ./util/setup.sh"
    exit 1
fi

# Activate virtual environment
source .venv/bin/activate

echo "Starting API server on http://localhost:8000"
python src/api.py
