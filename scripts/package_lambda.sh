#!/bin/bash
# Lambda Deployment Package Builder
# This script packages the Python Lambda function with all dependencies

set -e  # Exit on error

# Configuration
BUILD_DIR="build/lambda"
OUTPUT_DIR="dist"
ZIP_NAME="payment_governor_lambda.zip"
PYTHON_VERSION="python3.11"

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${BLUE}Starting Lambda deployment package build...${NC}"

# Clean previous build
echo -e "${BLUE}Cleaning previous build artifacts...${NC}"
rm -rf "$BUILD_DIR"
rm -rf "$OUTPUT_DIR"
mkdir -p "$BUILD_DIR"
mkdir -p "$OUTPUT_DIR"

# Install dependencies
echo -e "${BLUE}Installing Python dependencies...${NC}"
pip install -r requirements.txt -t "$BUILD_DIR" --upgrade --quiet

# Copy backend code
echo -e "${BLUE}Copying backend code...${NC}"
cp -r backend/* "$BUILD_DIR/"

# Remove unnecessary files to reduce package size
echo -e "${BLUE}Cleaning up unnecessary files...${NC}"
cd "$BUILD_DIR"

# Remove test files and cache
find . -type d -name "tests" -exec rm -rf {} + 2>/dev/null || true
find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find . -type f -name "*.pyc" -delete
find . -type f -name "*.pyo" -delete
find . -type f -name "*.dist-info" -exec rm -rf {} + 2>/dev/null || true

# Remove development dependencies (not needed in Lambda)
rm -rf hypothesis* 2>/dev/null || true
rm -rf pytest* 2>/dev/null || true
rm -rf moto* 2>/dev/null || true
rm -rf _pytest* 2>/dev/null || true

cd ../..

# Create ZIP file
echo -e "${BLUE}Creating deployment package...${NC}"
cd "$BUILD_DIR"
zip -r "../../$OUTPUT_DIR/$ZIP_NAME" . -q
cd ../..

# Get package size
PACKAGE_SIZE=$(du -h "$OUTPUT_DIR/$ZIP_NAME" | cut -f1)

echo -e "${GREEN}✓ Lambda deployment package created successfully!${NC}"
echo -e "${GREEN}  Location: $OUTPUT_DIR/$ZIP_NAME${NC}"
echo -e "${GREEN}  Size: $PACKAGE_SIZE${NC}"

# Check if package is within Lambda limits
PACKAGE_SIZE_BYTES=$(stat -f%z "$OUTPUT_DIR/$ZIP_NAME" 2>/dev/null || stat -c%s "$OUTPUT_DIR/$ZIP_NAME" 2>/dev/null)
MAX_SIZE=$((50 * 1024 * 1024))  # 50 MB

if [ "$PACKAGE_SIZE_BYTES" -gt "$MAX_SIZE" ]; then
    echo -e "${RED}⚠ Warning: Package size exceeds 50MB Lambda limit!${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Package size is within Lambda limits${NC}"
