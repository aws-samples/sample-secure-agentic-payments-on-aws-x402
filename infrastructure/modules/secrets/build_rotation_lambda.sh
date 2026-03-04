#!/bin/bash
# Build script for rotation Lambda deployment package

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "Building rotation Lambda deployment package..."

# Create temporary directory
TEMP_DIR=$(mktemp -d)
trap "rm -rf $TEMP_DIR" EXIT

# Copy rotation script
cp rotation.py "$TEMP_DIR/"

# Create ZIP file
cd "$TEMP_DIR"
zip -q rotation_lambda.zip rotation.py

# Move to module directory
mv rotation_lambda.zip "$SCRIPT_DIR/"

echo "✓ Rotation Lambda package created: rotation_lambda.zip"
