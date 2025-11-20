#!/bin/bash

# Build script for Linux executable

echo "========================================"
echo "VM Health Checker - Linux Build"
echo "========================================"
echo ""

# Check if PyInstaller is installed
if ! python3 -c "import PyInstaller" 2>/dev/null; then
    echo "ERROR: PyInstaller is not installed"
    echo "Please run: pip3 install pyinstaller"
    exit 1
fi

# Check if requirements are installed
echo "Checking dependencies..."
if ! python3 -c "import paramiko, pywinrm, yaml, openpyxl, boto3, azure.mgmt.compute, azure.identity, psutil" 2>/dev/null; then
    echo "ERROR: Required dependencies are not installed"
    echo "Please run: pip3 install -r requirements.txt"
    exit 1
fi

echo ""
echo "Building Linux executable..."
echo ""

# Clean previous build
rm -rf build dist vmhealthcheck

# Build with PyInstaller
pyinstaller --clean vmhealthcheck.spec

if [ $? -ne 0 ]; then
    echo ""
    echo "ERROR: Build failed"
    exit 1
fi

# Copy executable to root directory
if [ -f dist/vmhealthcheck ]; then
    cp dist/vmhealthcheck vmhealthcheck
    chmod +x vmhealthcheck
    echo ""
    echo "========================================"
    echo "Build completed successfully!"
    echo "========================================"
    echo ""
    echo "Executable: vmhealthcheck"
    echo "Size: $(du -h vmhealthcheck | cut -f1)"
    echo ""
    echo "Test the executable:"
    echo "  ./vmhealthcheck --help"
    echo ""
else
    echo ""
    echo "ERROR: Executable not found in dist directory"
    exit 1
fi
