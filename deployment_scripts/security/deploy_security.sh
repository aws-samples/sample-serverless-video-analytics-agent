#!/bin/bash
# Main Security Deployment Script
# Runs all security steps in sequence

set -e

echo "=========================================="
echo "🔒 FaceToHealth API - Security Deployment"
echo "=========================================="
echo ""

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "This will secure your API with:"
echo "  1. Rate limiting & monitoring"
echo "  2. API key authentication"
echo "  3. CORS configuration"
echo ""
echo "Estimated time: 15-20 minutes"
echo ""

read -p "Continue? (y/n) " -n 1 -r
echo ""
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Security deployment cancelled"
    exit 1
fi

START_TIME=$(date +%s)

# ============================================
# Step 1: Add Monitoring & Rate Limiting
# ============================================
echo ""
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}Step 1/3: Add Monitoring & Rate Limiting${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

bash "$SCRIPT_DIR/step1_add_monitoring.sh"

echo ""
echo -e "${GREEN}✓ Step 1 Complete${NC}"
echo ""
read -p "Press Enter to continue to Step 2..."

# ============================================
# Step 2: Add API Key Authentication
# ============================================
echo ""
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}Step 2/3: Add API Key Authentication${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

bash "$SCRIPT_DIR/step2_add_api_key_auth.sh"

echo ""
echo -e "${GREEN}✓ Step 2 Complete${NC}"
echo ""
read -p "Press Enter to continue to Step 3..."

# ============================================
# Step 3: Restrict CORS (Optional)
# ============================================
echo ""
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}Step 3/3: Restrict CORS (Optional)${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

echo "Do you want to restrict CORS to a specific domain?"
echo "  - Yes: Enter your domain (e.g., https://yourdomain.com)"
echo "  - No: Press Enter to skip (CORS will remain open to all origins)"
echo ""
read -p "Domain (or Enter to skip): " CORS_DOMAIN

if [ -n "$CORS_DOMAIN" ]; then
    echo "Restricting CORS to: $CORS_DOMAIN"
    bash "$SCRIPT_DIR/step3_restrict_cors.sh"
else
    echo -e "${YELLOW}⚠ Skipping CORS restriction - API will accept requests from any origin${NC}"
    echo "You can run step3_restrict_cors.sh later to restrict CORS"
fi

# ============================================
# Summary
# ============================================
END_TIME=$(date +%s)
DURATION=$((END_TIME - START_TIME))
MINUTES=$((DURATION / 60))
SECONDS=$((DURATION % 60))

echo ""
echo "=========================================="
echo -e "${GREEN}🎉 Security Deployment Complete! 🎉${NC}"
echo "=========================================="
echo ""
echo "Time taken: ${MINUTES}m ${SECONDS}s"
echo ""
echo "Security features enabled:"
echo "  ✓ Rate limiting (10 req/sec)"
echo "  ✓ Cost alerts (\$50 threshold)"
echo "  ✓ CloudWatch alarms (4 alarms)"
echo "  ✓ API key authentication"
echo "  ✓ Lambda authorizer"
if [ -n "$CORS_DOMAIN" ]; then
    echo "  ✓ CORS restricted to: $CORS_DOMAIN"
else
    echo "  ⚠ CORS open to all origins"
fi
echo ""
echo "API Key saved in: ../API_KEY.txt"
echo ""
echo "Next steps:"
echo "  1. Update your UI with the API key"
echo "  2. Test the API with the new authentication"
echo "  3. Monitor CloudWatch alarms"
echo ""
echo "Documentation:"
echo "  - SECURITY_IMPLEMENTATION_COMPLETE.md"
echo "  - API_QUICK_REFERENCE.md"
echo ""

