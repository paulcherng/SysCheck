#!/bin/bash
# CI System Test Script for VM Health Checker
# This script runs system tests in a CI/CD environment

set -e

echo "========================================="
echo "VM Health Checker - System Tests"
echo "========================================="

# Check for required environment variables
if [ -z "$TEST_INVENTORY_FILE" ]; then
    echo "ERROR: TEST_INVENTORY_FILE environment variable not set"
    echo "Please set TEST_INVENTORY_FILE to point to your test inventory JSON file"
    exit 1
fi

if [ ! -f "$TEST_INVENTORY_FILE" ]; then
    echo "ERROR: Test inventory file not found: $TEST_INVENTORY_FILE"
    exit 1
fi

# Set output directory
OUTPUT_DIR="${OUTPUT_DIR:-test_results}"
mkdir -p "$OUTPUT_DIR"

echo ""
echo "Configuration:"
echo "  Inventory: $TEST_INVENTORY_FILE"
echo "  Output: $OUTPUT_DIR"
echo ""

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo "ERROR: python3 not found"
    exit 1
fi

# Check if vmhealthcheck executable exists
if [ -f "vmhealthcheck" ]; then
    echo "Using vmhealthcheck executable"
    EXECUTABLE="./vmhealthcheck"
elif [ -f "dist/vmhealthcheck" ]; then
    echo "Using dist/vmhealthcheck executable"
    EXECUTABLE="./dist/vmhealthcheck"
elif [ -f "main.py" ]; then
    echo "Using python main.py"
    EXECUTABLE="python3 main.py"
else
    echo "ERROR: vmhealthcheck executable or main.py not found"
    exit 1
fi

# Run system tests
echo ""
echo "Running system tests..."
echo ""

python3 tests/system/run_system_tests.py \
    --inventory "$TEST_INVENTORY_FILE" \
    --output "$OUTPUT_DIR" \
    --verbose

EXIT_CODE=$?

echo ""
echo "========================================="
if [ $EXIT_CODE -eq 0 ]; then
    echo "✓ All system tests passed"
else
    echo "✗ Some system tests failed"
fi
echo "========================================="
echo ""
echo "Test results saved to: $OUTPUT_DIR"
echo "  - system_test_results.json"
echo "  - system_test_log.txt"
echo ""

exit $EXIT_CODE
