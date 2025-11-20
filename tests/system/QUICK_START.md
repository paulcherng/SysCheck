# System Tests - Quick Start

## Prerequisites

1. Test VMs configured and accessible
2. Python 3.8+ installed
3. Dependencies installed: `pip install -r requirements.txt`

## Quick Run

### 1. Create Test Inventory

```bash
# Copy template
cp tests/system/test_inventory_template.json test_inventory.json

# Edit and add your VM details
nano test_inventory.json  # or use your preferred editor
```

### 2. Run Tests

```bash
# Run all tests
python tests/system/run_system_tests.py --inventory test_inventory.json

# Run specific suite
python tests/system/run_system_tests.py --inventory test_inventory.json --suite functional

# Run with verbose output
python tests/system/run_system_tests.py --inventory test_inventory.json --verbose
```

### 3. Check Results

```bash
# View summary
cat test_results/system_test_log.txt | tail -20

# View detailed results
cat test_results/system_test_results.json
```

## Available Test Suites

- `functional` - Core functionality tests (remote/local mode, all checks)
- `output_formats` - JSON, CSV, Excel output validation
- `remediation` - Remediation workflow tests
- `performance` - Concurrent VM checking (10/50/100 VMs)
- `security` - Credential protection tests
- `error_handling` - Error handling and resilience tests

## Common Commands

```bash
# Run only fast tests (functional + output_formats)
python tests/system/run_system_tests.py \
    --inventory test_inventory.json \
    --suite functional \
    --suite output_formats

# Run performance tests only
python tests/system/run_system_tests.py \
    --inventory test_inventory.json \
    --suite performance

# Run with custom output directory
python tests/system/run_system_tests.py \
    --inventory test_inventory.json \
    --output my_test_results
```

## Using CI Scripts

### Linux/Mac
```bash
export TEST_INVENTORY_FILE=test_inventory.json
./tests/system/ci_system_tests.sh
```

### Windows
```cmd
set TEST_INVENTORY_FILE=test_inventory.json
tests\system\ci_system_tests.bat
```

## Troubleshooting

### Connection Issues
- Verify VMs are running and accessible
- Check firewall rules (SSH port 22, WinRM port 5986)
- Test manual connection: `ssh user@host` or `Test-WSMan`

### Authentication Issues
- Verify credentials in inventory file
- Check username format (DOMAIN\user for Windows)
- Verify sudo password for Linux VMs

### Test Failures
- Review log: `test_results/system_test_log.txt`
- Run failing test individually with `--verbose`
- Check VM configuration matches requirements

## Expected Duration

- **Functional Tests**: 10-15 minutes
- **Output Format Tests**: 5-10 minutes
- **Remediation Tests**: 5 minutes
- **Performance Tests**: 20-30 minutes
- **Security Tests**: 5-10 minutes
- **Error Handling Tests**: 5-10 minutes

**Total (all suites)**: 50-80 minutes

## Next Steps

For detailed information, see:
- Full execution guide: `tests/system/EXECUTION_GUIDE.md`
- Test suite documentation: `tests/system/README.md`
- System testing guide: `tests/SYSTEM_TESTING.md`
