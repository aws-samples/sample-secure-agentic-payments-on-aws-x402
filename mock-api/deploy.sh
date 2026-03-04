#!/bin/bash
# Deploy Weather API to AWS Lambda

set -e

echo "📦 Creating Lambda deployment package..."

# Create deployment directory
rm -rf package
mkdir -p package

# Install dependencies for Lambda (Linux x86_64)
echo "Installing dependencies for Lambda runtime..."
pip install -r requirements.txt \
  --platform manylinux2014_x86_64 \
  --target package/ \
  --only-binary=:all: \
  --python-version 3.11

# Copy application code
cp app.py package/

# Create ZIP file
cd package
zip -r ../weather-api-lambda.zip . > /dev/null
cd ..

echo "✅ Deployment package created: weather-api-lambda.zip"
echo "📊 Package size: $(du -h weather-api-lambda.zip | cut -f1)"

# Clean up
rm -rf package

echo ""
echo "Next steps:"
echo "1. cd ../infrastructure"
echo "2. terraform apply"
echo "3. Get the API Gateway URL from outputs"
