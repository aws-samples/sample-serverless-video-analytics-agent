#!/bin/bash
# Step 3: Build Docker Image
# This script builds the Docker container image for Lambda

set -e

echo "=========================================="
echo "Step 3: Build Docker Image"
echo "=========================================="
echo ""

# Configuration
IMAGE_NAME="${IMAGE_NAME:-facetohealth-api}"
REGION="${AWS_REGION:-us-east-1}"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

# Navigate to project root
cd "$(dirname "$0")/.."

echo "Configuration:"
echo "  Image: $IMAGE_NAME"
echo "  Platform: linux/arm64"
echo "  Build context: $(pwd)"
echo ""

# Build Docker image
echo "Building Docker image..."
echo "This may take 2-3 minutes..."
echo ""

docker build \
  --platform linux/arm64 \
  --provenance=false \
  --sbom=false \
  -t $IMAGE_NAME:latest \
  -f deployment/Dockerfile \
  .

echo ""
echo "=========================================="
echo -e "${GREEN}Step 3 Complete${NC}"
echo "=========================================="
echo ""
echo "Docker image built: $IMAGE_NAME:latest"
echo ""
echo "Verify image:"
echo "  docker images | grep $IMAGE_NAME"
echo ""
echo "Next step: Run step4_push_to_ecr.sh"
