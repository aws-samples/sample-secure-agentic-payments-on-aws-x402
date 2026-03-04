#!/bin/bash
set -e

# Deploy Frontend to AWS Amplify (Manual Method)
# This script builds the frontend and creates a deployment package

echo "==================================="
echo "Frontend Amplify Deployment Script"
echo "==================================="

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Configuration
FRONTEND_DIR="frontend"
BUILD_DIR="frontend/out"
DEPLOY_DIR="frontend-deploy"
ZIP_FILE="frontend-amplify-deploy.zip"

# Check if frontend directory exists
if [ ! -d "$FRONTEND_DIR" ]; then
    echo -e "${RED}Error: Frontend directory not found${NC}"
    exit 1
fi

# Step 1: Install dependencies
echo -e "${YELLOW}Step 1: Installing dependencies...${NC}"
cd $FRONTEND_DIR
npm ci 2>&1 | tee ../frontend-install.log
cd ..

# Step 2: Build the frontend
echo -e "${YELLOW}Step 2: Building frontend...${NC}"
cd $FRONTEND_DIR
npm run build 2>&1 | tee ../frontend-build.log
cd ..

# Step 3: Create deployment directory
echo -e "${YELLOW}Step 3: Creating deployment package...${NC}"
rm -rf $DEPLOY_DIR
mkdir -p $DEPLOY_DIR

# Copy necessary files
cp -r $BUILD_DIR/* $DEPLOY_DIR/
[ -d "$FRONTEND_DIR/public" ] && cp -r $FRONTEND_DIR/public/* $DEPLOY_DIR/ 2>/dev/null || true

# Step 4: Create zip file
echo -e "${YELLOW}Step 4: Creating zip file...${NC}"
cd $DEPLOY_DIR
zip -r ../$ZIP_FILE . > /dev/null 2>&1
cd ..

# Step 5: Get deployment info
echo -e "${GREEN}✓ Build complete!${NC}"
echo ""
echo "Deployment package created: $ZIP_FILE"
echo "Size: $(du -h $ZIP_FILE | cut -f1)"
echo ""
echo "==================================="
echo "Next Steps:"
echo "==================================="
echo ""
echo "Option 1: Deploy via AWS CLI"
echo "  aws amplify create-app --name payment-governor-frontend --region us-east-1"
echo "  # Note the app-id from output"
echo "  aws amplify create-deployment --app-id <app-id> --branch-name main"
echo ""
echo "Option 2: Deploy via Amplify Console"
echo "  1. Go to AWS Amplify Console"
echo "  2. Click 'New app' > 'Deploy without Git'"
echo "  3. Upload: $ZIP_FILE"
echo "  4. Configure environment variables:"
echo "     - AWS_REGION=us-east-1"
echo "     - LAMBDA_FUNCTION_NAME=payment-governor-dev"
echo "     - NEXT_PUBLIC_WEATHER_API_URL=<your-weather-api-url from terraform output>"
echo ""
echo "Option 3: Use Amplify CLI"
echo "  cd $FRONTEND_DIR"
echo "  amplify init"
echo "  amplify add hosting"
echo "  amplify publish"
echo ""
echo "==================================="

# Cleanup
rm -rf $DEPLOY_DIR

echo -e "${GREEN}✓ Deployment package ready!${NC}"
