# System Test Execution Guide

## Overview

This guide provides step-by-step instructions for executing the VM Health Checker system tests. System tests validate the complete application in real-world scenarios with actual VMs.

## Prerequisites

### 1. Test Environment Setup

You need access to test VMs with the following configurations:

#### Required VMs

1. **Windows Server 2022 (Domain-Joined)**
   - Joined to Active Directory domain
   - WinRM enabled (HTTPS on port 5986)
   - Windows Defender or ESET installed
   - NTP configured
   - Test credentials configured

2. **Windows Server 2022 (Standalone)**
   - Not domain-joined (workgroup)
   - WinRM enabled (HTTPS on port 5986)
   - Windows Defender installed
   - NTP configured
   - Local admin credentials

3. **Ubuntu 22.04 LTS**
   - SSH enabled (port 22)
   - ClamAV installed
   - chrony configured
   - sudo access configured
   - Test user with password

4. **CentOS 8 Stream**
   - SSH enabled (port 22)
   - Antivirus installed (optional)
   - chronyd configured
   - sudo access configured
   - Test user with password

5. **Rocky Linux 9**
   - SSH enabled (port 22)
   - Antivirus installed (optional)
   - chronyd configured
   - sudo access configured
   - Test user with password

### 2. Network Configuration

- All test VMs must be accessible from the test controller machine
- Firewall rules must allow:
  - SSH (port 22) for Linux VMs
  - WinRM HTTPS (port 5986) for Windows VMs
- DNS resolution or IP addresses configured

### 3. Software Requirements

- Python 3.8 or higher
- All dependencies from requirements.txt installed
- VM Health Checker built (executable or source)

## Step-by-Step Execution

### Step 1: Prepare Test Inventory

1. Copy the template:
   ```bash
   cp tests/system/test_inventory_template.json test_inventory.json
   ```

2. Edit `test_inventory.json` and replace placeholders:
   - Update IP addresses or hostnames
   - Replace `REPLACE_WITH_PASSWORD` with actual passwords
   - Replace `REPLACE_WITH_SUDO_PASSWORD` with sudo passwords
   - Verify all VM details are correct

3. Secure the inventory file:
   ```bash
   # Linux/Mac
   chmod 600 test_inventory.json
   
   # Windows
   icacls test_inventory.json /inheritance:r /grant:r "%USERNAME%:F"
   ```

### Step 2: Verify VM Connectivity

Before running tests, verify you can connect to all VMs:

#### Test SSH Connections (Linux VMs)
```bash
# Ubuntu
ssh testuser@192.168.1.102

# CentOS
ssh testuser@192.168.1.103

# Rocky Linux
ssh testuser@192.168.1.104
```

#### Test WinRM Connections (Windows VMs)
```powershell
# Test WinRM
Test-WSMan -ComputerName 192.168.1.100 -Port 5986 -UseSSL
Test-WSMan -ComputerName 192.168.1.101 -Port 5986 -UseSSL
```

### Step 3: Run System Tests

#### Option A: Run All Tests

```bash
# Linux/Mac
python tests/system/run_system_tests.py \
    --inventory test_inventory.json \
    --output test_results \
    --verbose

# Windows
python tests\system\run_system_tests.py ^
    --inventory test_inventory.json ^
    --output test_results ^
    --verbose
```

#### Option B: Run Specific Test Suites

```bash
# Functional tests only
python tests/system/run_system_tests.py \
    --inventory test_inventory.json \
    --suite functional

# Performance tests only
python tests/system/run_system_tests.py \
    --inventory test_inventory.json \
    --suite performance

# Multiple specific suites
python tests/system/run_system_tests.py \
    --inventory test_inventory.json \
    --suite functional \
    --suite output_formats \
    --suite security
```

#### Option C: Use CI Scripts

```bash
# Linux/Mac
export TEST_INVENTORY_FILE=test_inventory.json
./tests/system/ci_system_tests.sh

# Windows
set TEST_INVENTORY_FILE=test_inventory.json
tests\system\ci_system_tests.bat
```

### Step 4: Monitor Test Execution

System tests can take 30-60 minutes to complete. Monitor progress:

1. **Console Output**: Watch for test progress messages
2. **Log File**: Tail the log file in another terminal:
   ```bash
   tail -f test_results/system_test_log.txt
   ```

### Step 5: Review Test Results

After tests complete, review the results:

#### 1. Check Summary
```bash
# View test summary
cat test_results/system_test_log.txt | grep -A 10 "SYSTEM TEST SUMMARY"
```

#### 2. Review JSON Results
```bash
# View detailed results
cat test_results/system_test_results.json | python -m json.tool
```

#### 3. Check Individual Test Outputs
```bash
# List all output directories
ls -la test_results/

# Check specific test outputs
ls -la test_results/functional_remote_all/
ls -la test_results/perf_10_vms/
```

## Test Suite Details

### Functional Tests
- **Duration**: 10-15 minutes
- **Tests**:
  - Remote mode with all VMs
  - Remote mode with single Windows VM
  - Remote mode with single Linux VM
  - Local mode execution
  - All check modules

### Output Format Tests
- **Duration**: 5-10 minutes
- **Tests**:
  - JSON format generation and validation
  - CSV format generation and validation
  - Excel format generation and validation
  - Multiple formats simultaneously
  - Hostname in all formats

### Remediation Tests
- **Duration**: 5 minutes
- **Tests**:
  - Remediation flag acceptance
  - Remediation guidance in output
  - No remediation by default

### Performance Tests
- **Duration**: 20-30 minutes
- **Tests**:
  - Single VM execution time
  - Concurrent 10 VMs
  - Concurrent 50 VMs
  - Concurrent 100 VMs
  - Performance metrics logging

### Security Tests
- **Duration**: 5-10 minutes
- **Tests**:
  - Passwords not in logs
  - Passwords not in reports
  - SSH keys not in output
  - Secure connection protocols

### Error Handling Tests
- **Duration**: 5-10 minutes
- **Tests**:
  - Unreachable VM handling
  - Authentication failure handling
  - Mixed success and failure
  - Invalid inventory handling
  - Error logging

## Troubleshooting

### Connection Failures

**Problem**: Cannot connect to VMs

**Solutions**:
1. Verify VM is running and accessible
2. Check firewall rules
3. Verify credentials in inventory file
4. Test manual connection (SSH/WinRM)
5. Check network connectivity

### Authentication Failures

**Problem**: Authentication errors

**Solutions**:
1. Verify passwords are correct
2. Check username format (DOMAIN\user for Windows)
3. Verify sudo password for Linux VMs
4. Check account permissions

### Timeout Errors

**Problem**: Tests timeout

**Solutions**:
1. Increase timeout values in test code
2. Check VM performance (CPU/memory)
3. Verify network latency
4. Run fewer concurrent tests

### Missing Dependencies

**Problem**: Import errors or missing modules

**Solutions**:
1. Install all requirements:
   ```bash
   pip install -r requirements.txt
   pip install -r requirements-dev.txt
   ```
2. Verify Python version (3.8+)
3. Check virtual environment activation

### Test Failures

**Problem**: Specific tests fail

**Solutions**:
1. Review test log for error details
2. Run failing test individually with verbose output
3. Verify VM configuration matches requirements
4. Check test expectations vs. actual VM state

## Best Practices

### 1. Test Environment Isolation
- Use dedicated test VMs
- Don't run tests on production systems
- Isolate test network if possible

### 2. Credential Management
- Store inventory file securely
- Use environment variables for sensitive data
- Don't commit credentials to version control
- Rotate test credentials regularly

### 3. Test Scheduling
- Run full system tests weekly
- Run smoke tests (functional only) daily
- Run before major releases
- Schedule during low-usage periods

### 4. Result Archiving
- Archive test results with timestamps
- Keep results for trend analysis
- Compare results across versions
- Document any anomalies

### 5. Continuous Improvement
- Update tests as features are added
- Add tests for bug fixes
- Review and optimize slow tests
- Keep test documentation current

## CI/CD Integration

### GitHub Actions Example

```yaml
name: System Tests

on:
  schedule:
    - cron: '0 2 * * 0'  # Weekly on Sunday at 2 AM
  workflow_dispatch:  # Manual trigger

jobs:
  system-test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: '3.8'
      
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install -r requirements-dev.txt
      
      - name: Create test inventory
        run: |
          echo '${{ secrets.TEST_INVENTORY }}' > test_inventory.json
      
      - name: Run system tests
        run: |
          export TEST_INVENTORY_FILE=test_inventory.json
          ./tests/system/ci_system_tests.sh
      
      - name: Upload test results
        if: always()
        uses: actions/upload-artifact@v2
        with:
          name: system-test-results
          path: test_results/
      
      - name: Notify on failure
        if: failure()
        run: |
          # Send notification (email, Slack, etc.)
          echo "System tests failed!"
```

### GitLab CI Example

```yaml
system-tests:
  stage: test
  only:
    - schedules
    - web
  script:
    - pip install -r requirements.txt
    - echo "$TEST_INVENTORY" > test_inventory.json
    - export TEST_INVENTORY_FILE=test_inventory.json
    - ./tests/system/ci_system_tests.sh
  artifacts:
    when: always
    paths:
      - test_results/
    expire_in: 30 days
  allow_failure: false
```

## Reporting

### Generate Summary Report

After tests complete, generate a summary:

```bash
python -c "
import json
with open('test_results/system_test_results.json') as f:
    results = json.load(f)
    summary = results['summary']
    print(f'Total Tests: {summary[\"total_tests\"]}')
    print(f'Passed: {summary[\"passed\"]}')
    print(f'Failed: {summary[\"failed\"]}')
    print(f'Skipped: {summary[\"skipped\"]}')
    print(f'Success Rate: {summary[\"passed\"]/summary[\"total_tests\"]*100:.1f}%')
"
```

### Email Report Template

```
Subject: VM Health Checker System Test Results - [DATE]

System Test Execution Summary
==============================

Execution Time: [START] - [END]
Total Duration: [DURATION]

Results:
--------
Total Tests: [TOTAL]
Passed: [PASSED] ✓
Failed: [FAILED] ✗
Skipped: [SKIPPED] -

Success Rate: [RATE]%

Test Suites:
------------
- Functional: [STATUS]
- Output Formats: [STATUS]
- Remediation: [STATUS]
- Performance: [STATUS]
- Security: [STATUS]
- Error Handling: [STATUS]

Details:
--------
Full results: [LINK_TO_RESULTS]
Log file: [LINK_TO_LOG]

[ADDITIONAL_NOTES]
```

## Conclusion

Following this guide ensures comprehensive system testing of the VM Health Checker. Regular execution of these tests validates that the application works correctly in real-world scenarios and helps catch issues before they reach production.

For questions or issues, refer to:
- Main documentation: README.md
- Integration tests: tests/integration/README.md
- System test code: tests/system/
