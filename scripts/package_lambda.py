#!/usr/bin/env python3
"""
Lambda Deployment Package Builder

This script packages the Python Lambda function with all dependencies
into a ZIP file ready for deployment to AWS Lambda.
"""

import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path


class Colors:
    """ANSI color codes for terminal output"""
    GREEN = '\033[0;32m'
    BLUE = '\033[0;34m'
    RED = '\033[0;31m'
    YELLOW = '\033[1;33m'
    NC = '\033[0m'  # No Color


def print_status(message: str, color: str = Colors.BLUE):
    """Print colored status message"""
    print(f"{color}{message}{Colors.NC}")


def print_success(message: str):
    """Print success message"""
    print(f"{Colors.GREEN}✓ {message}{Colors.NC}")


def print_error(message: str):
    """Print error message"""
    print(f"{Colors.RED}✗ {message}{Colors.NC}")


def print_warning(message: str):
    """Print warning message"""
    print(f"{Colors.YELLOW}⚠ {message}{Colors.NC}")


def clean_build_artifacts(build_dir: Path, output_dir: Path):
    """Remove previous build artifacts"""
    print_status("Cleaning previous build artifacts...")
    
    if build_dir.exists():
        shutil.rmtree(build_dir)
    if output_dir.exists():
        shutil.rmtree(output_dir)
    
    build_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)


def install_dependencies(build_dir: Path, requirements_file: Path):
    """Install Python dependencies to build directory for Lambda (Linux x86_64)"""
    print_status("Installing Python dependencies for Lambda (Linux x86_64)...")
    
    try:
        # Use system pip with platform specification for Lambda compatibility
        # Install with --only-binary to get Linux wheels
        subprocess.run(
            [
                "/usr/bin/python3", "-m", "pip", "install",
                "-r", str(requirements_file),
                "-t", str(build_dir),
                "--platform", "manylinux2014_x86_64",
                "--python-version", "3.13",
                "--only-binary", ":all:",
                "--upgrade"
            ],
            check=True,
            capture_output=True
        )
        
        print_success("Dependencies installed successfully for Lambda")
    except subprocess.CalledProcessError as e:
        print_error(f"Failed to install dependencies: {e.stderr.decode()}")
        sys.exit(1)


def copy_backend_code(backend_dir: Path, build_dir: Path):
    """Copy backend code to build directory preserving backend folder structure"""
    print_status("Copying backend code...")
    
    # Create backend folder in build directory
    backend_build_dir = build_dir / "backend"
    backend_build_dir.mkdir(exist_ok=True)
    
    for item in backend_dir.iterdir():
        if item.is_file():
            shutil.copy2(item, backend_build_dir / item.name)
        elif item.is_dir() and item.name != "__pycache__":
            shutil.copytree(item, backend_build_dir / item.name, dirs_exist_ok=True)
    
    print_success("Backend code copied successfully")


def cleanup_unnecessary_files(build_dir: Path):
    """Remove unnecessary files to reduce package size"""
    print_status("Cleaning up unnecessary files...")
    
    # Patterns to remove
    patterns_to_remove = [
        "tests",
        "__pycache__",
        "*.pyc",
        "*.pyo",
        "*.dist-info",
        "hypothesis*",
        "pytest*",
        "moto*",
        "_pytest*",
        "*.egg-info"
    ]
    
    removed_count = 0
    
    for pattern in patterns_to_remove:
        if "*" in pattern:
            # Handle wildcard patterns
            for item in build_dir.rglob(pattern):
                try:
                    if item.is_dir():
                        shutil.rmtree(item)
                    else:
                        item.unlink()
                    removed_count += 1
                except Exception:
                    pass
        else:
            # Handle exact directory names
            for item in build_dir.rglob(pattern):
                try:
                    if item.is_dir():
                        shutil.rmtree(item)
                        removed_count += 1
                except Exception:
                    pass
    
    print_success(f"Cleaned up {removed_count} unnecessary items")


def create_zip_package(build_dir: Path, output_file: Path):
    """Create ZIP file from build directory"""
    print_status("Creating deployment package...")
    
    with zipfile.ZipFile(output_file, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(build_dir):
            for file in files:
                file_path = Path(root) / file
                arcname = file_path.relative_to(build_dir)
                zipf.write(file_path, arcname)
    
    print_success("Deployment package created successfully")


def check_package_size(output_file: Path):
    """Check if package size is within Lambda limits"""
    size_bytes = output_file.stat().st_size
    size_mb = size_bytes / (1024 * 1024)
    
    # Lambda limits
    MAX_SIZE_MB = 50  # Direct upload limit
    MAX_SIZE_UNZIPPED_MB = 250  # Unzipped limit
    
    print_success(f"Package size: {size_mb:.2f} MB")
    
    if size_mb > MAX_SIZE_MB:
        print_warning(
            f"Package size ({size_mb:.2f} MB) exceeds direct upload limit ({MAX_SIZE_MB} MB)"
        )
        print_warning("You'll need to upload via S3")
        return False
    
    print_success("Package size is within Lambda direct upload limits")
    return True


def main():
    """Main packaging workflow"""
    # Configuration
    project_root = Path(__file__).parent.parent
    build_dir = project_root / "build" / "lambda"
    output_dir = project_root / "dist"
    output_file = output_dir / "payment_governor_lambda.zip"
    backend_dir = project_root / "backend"
    requirements_file = project_root / "requirements.txt"
    
    print_status("=" * 60)
    print_status("Lambda Deployment Package Builder")
    print_status("=" * 60)
    
    # Validate required files exist
    if not backend_dir.exists():
        print_error(f"Backend directory not found: {backend_dir}")
        sys.exit(1)
    
    if not requirements_file.exists():
        print_error(f"Requirements file not found: {requirements_file}")
        sys.exit(1)
    
    try:
        # Step 1: Clean previous build
        clean_build_artifacts(build_dir, output_dir)
        
        # Step 2: Install dependencies
        install_dependencies(build_dir, requirements_file)
        
        # Step 3: Copy backend code
        copy_backend_code(backend_dir, build_dir)
        
        # Step 4: Cleanup unnecessary files
        cleanup_unnecessary_files(build_dir)
        
        # Step 5: Create ZIP package
        create_zip_package(build_dir, output_file)
        
        # Step 6: Check package size
        check_package_size(output_file)
        
        print_status("=" * 60)
        print_success(f"Deployment package ready: {output_file}")
        print_status("=" * 60)
        
    except Exception as e:
        print_error(f"Packaging failed: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
