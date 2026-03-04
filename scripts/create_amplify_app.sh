#!/bin/bash
set -e

# Create and configure AWS Amplify app via CLI
# This script creates an Amplify app without GitHub integration

echo "==================================="
echo "Creating AWS Amplify App"
echo "==================================="

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

# Configuration
APP_NAME="payment-governor-frontend"
REGION="us-east-1"
ENVIRONMENT="dev"

# Get Lambda function name from terraform output
cd infrastructure
LAMBDA_FUNCTION_NAME=$(terraform output -raw lambda_function_name 2>/dev/null || echo "payment-governor-dev")
WEATHER_API_URL=$(terraform output -raw weather_api_url 2>/dev/null || echo "")
cd ..

echo -e "${YELLOW}Configuration:${NC}"
echo "  App Name: $APP_NAME"
echo "  Region: $REGION"
echo "  Environment: $ENVIRONMENT"
echo "  Lambda Function: $LAMBDA_FUNCTION_NAME"
echo "  Weather API: $WEATHER_API_URL"
echo ""

# Check if app already exists
echo -e "${YELLOW}Checking for existing app...${NC}"
EXISTING_APP=$(aws amplify list-apps --region $REGION --query "apps[?name=='$APP_NAME'].appId" --output text 2>/dev/null || echo "")

if [ -n "$EXISTING_APP" ]; then
    echo -e "${YELLOW}App already exists with ID: $EXISTING_APP${NC}"
    APP_ID=$EXISTING_APP
else
    # Create Amplify app
    echo -e "${YELLOW}Creating Amplify app...${NC}"
    
    # Build spec for Next.js
    BUILD_SPEC=$(cat <<EOF
{
  "version": 1,
  "frontend": {
    "phases": {
      "preBuild": {
        "commands": [
          "npm ci"
        ]
      },
      "build": {
        "commands": [
          "npm run build"
        ]
      }
    },
    "artifacts": {
      "baseDirectory": ".next",
      "files": [
        "**/*"
      ]
    },
    "cache": {
      "paths": [
        "node_modules/**/*"
      ]
    }
  }
}
EOF
)

    APP_ID=$(aws amplify create-app \
        --name "$APP_NAME" \
        --region "$REGION" \
        --platform WEB \
        --environment-variables "LAMBDA_FUNCTION_NAME=$LAMBDA_FUNCTION_NAME,NEXT_PUBLIC_WEATHER_API_URL=$WEATHER_API_URL,REGION=$REGION" \
        --query 'app.appId' \
        --output text)
    
    echo -e "${GREEN}✓ App created with ID: $APP_ID${NC}"
fi

# Create branch
echo -e "${YELLOW}Creating branch...${NC}"
BRANCH_EXISTS=$(aws amplify list-branches --app-id "$APP_ID" --region "$REGION" --query "branches[?branchName=='main'].branchName" --output text 2>/dev/null || echo "")

if [ -z "$BRANCH_EXISTS" ]; then
    aws amplify create-branch \
        --app-id "$APP_ID" \
        --branch-name "main" \
        --region "$REGION" \
        --framework "Next.js - SSR" \
        --stage "PRODUCTION" \
        --enable-auto-build
    
    echo -e "${GREEN}✓ Branch created${NC}"
else
    echo -e "${YELLOW}Branch already exists${NC}"
fi

# Get app details
APP_URL=$(aws amplify get-app --app-id "$APP_ID" --region "$REGION" --query 'app.defaultDomain' --output text)

echo ""
echo "==================================="
echo -e "${GREEN}✓ Amplify App Ready!${NC}"
echo "==================================="
echo ""
echo "App ID: $APP_ID"
echo "Default Domain: $APP_URL"
echo "Console URL: https://console.aws.amazon.com/amplify/home?region=$REGION#/$APP_ID"
echo ""
echo "==================================="
echo "Next Steps:"
echo "==================================="
echo ""
echo "1. Build and deploy the frontend:"
echo "   ./scripts/deploy_frontend_amplify.sh"
echo ""
echo "2. Or deploy manually via console:"
echo "   https://console.aws.amazon.com/amplify/home?region=$REGION#/$APP_ID"
echo ""
echo "3. Access your app at:"
echo "   https://main.$APP_URL"
echo ""
echo "==================================="

# Save app ID for future use
echo "$APP_ID" > .amplify-app-id
echo -e "${GREEN}✓ App ID saved to .amplify-app-id${NC}"
