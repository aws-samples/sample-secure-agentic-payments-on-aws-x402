#!/bin/bash
set -e

# Upload deployment package to AWS Amplify

echo "==================================="
echo "Uploading to AWS Amplify"
echo "==================================="

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

# Configuration
APP_ID=$(cat .amplify-app-id 2>/dev/null || echo "")
BRANCH_NAME="main"
REGION="us-east-1"
ZIP_FILE="frontend-amplify-deploy.zip"

if [ -z "$APP_ID" ]; then
    echo -e "${RED}Error: App ID not found. Run ./scripts/create_amplify_app.sh first${NC}"
    exit 1
fi

if [ ! -f "$ZIP_FILE" ]; then
    echo -e "${RED}Error: Deployment package not found. Run ./scripts/deploy_frontend_amplify.sh first${NC}"
    exit 1
fi

echo -e "${YELLOW}Configuration:${NC}"
echo "  App ID: $APP_ID"
echo "  Branch: $BRANCH_NAME"
echo "  Region: $REGION"
echo "  Package: $ZIP_FILE"
echo ""

# Create deployment
echo -e "${YELLOW}Creating deployment...${NC}"
DEPLOYMENT=$(aws amplify create-deployment \
    --app-id "$APP_ID" \
    --branch-name "$BRANCH_NAME" \
    --region "$REGION" \
    --output json)

JOB_ID=$(echo "$DEPLOYMENT" | jq -r '.jobId')
ZIP_UPLOAD_URL=$(echo "$DEPLOYMENT" | jq -r '.zipUploadUrl')

echo -e "${GREEN}✓ Deployment created${NC}"
echo "  Job ID: $JOB_ID"
echo ""

# Upload zip file
echo -e "${YELLOW}Uploading deployment package...${NC}"
curl -X PUT \
    -H "Content-Type: application/zip" \
    --data-binary "@$ZIP_FILE" \
    "$ZIP_UPLOAD_URL" \
    --progress-bar \
    -o /dev/null

echo ""
echo -e "${GREEN}✓ Upload complete${NC}"
echo ""

# Start deployment
echo -e "${YELLOW}Starting deployment...${NC}"
aws amplify start-deployment \
    --app-id "$APP_ID" \
    --branch-name "$BRANCH_NAME" \
    --job-id "$JOB_ID" \
    --region "$REGION" \
    --source-url "$ZIP_UPLOAD_URL" \
    > /dev/null

echo -e "${GREEN}✓ Deployment started${NC}"
echo ""

# Get app URL
APP_URL=$(aws amplify get-app --app-id "$APP_ID" --region "$REGION" --query 'app.defaultDomain' --output text)

echo "==================================="
echo -e "${GREEN}✓ Deployment Initiated!${NC}"
echo "==================================="
echo ""
echo "Job ID: $JOB_ID"
echo "App URL: https://$BRANCH_NAME.$APP_URL"
echo "Console: https://console.aws.amazon.com/amplify/home?region=$REGION#/$APP_ID/$BRANCH_NAME/$JOB_ID"
echo ""
echo "Monitor deployment status:"
echo "  aws amplify get-job --app-id $APP_ID --branch-name $BRANCH_NAME --job-id $JOB_ID --region $REGION"
echo ""
echo "==================================="
