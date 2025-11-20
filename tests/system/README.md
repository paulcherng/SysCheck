# System Testing Suite

## Overview

This directory contains system-level tests that validate the VM Health Checker in real-world scenarios with actual VMs. These tests are designed to be run in a test environment with Windows Server 2022, Ubuntu 22.04, CentOS 8, and Rocky Linux 9 VMs.

## Prerequisites

### Test Environment Requirements

1. **Test VMs**:
   - Windows Server 2022 (domain-joined and standalone)
   - Ubuntu 22.04 LTS
   - CentOS 8 Stream
   - Rocky Linux 9

2. **Network Configuration**:
   - All VMs accessible from test controller
   - SSH enabled on Linux VMs
   - WinRM enabled on Windows VMs
   - Appropriate firewall rules

3. **VM Configuration**:
   - Test credentials configured
   - Antivirus software installed
   - NTP configured
   - Logging configured

4. **Test Inventory File**:
   - Create `test_inventory.json` with all test VMs
   - Include credentials and connection details

## Running System Tests

### Quick Start

```bash
# Run all system tests
python tests/system/run_system_tests.py --inventory test_inventory.json

# Run specific test suite
python tests/system/run_system_tests.py --inventory test_inventory.json --suite functional

# Run with detailed output
python tests/system/run_system_tests.py --inventory test_inventory.json --verbose

# Generate test report
python tests/system/run_system_tests.py --inventory test_inventory.json --report test_report.html
```

### Test Suites

1. **Functional Tests** (`test_functional.py`):
   - Remote mode execution
   - Local mode execution
   - All check modules
   - Error handling

2. **Output Format Tests** (`test_output_formats.py`):
   - JSON format validation
   - CSV format validation
   - Excel format validation
   - Multi-format consistency

3. **Remediation Tests** (`test_remediation.py`):
   - Antivirus definition update
   - Antivirus full scan
   - Security update installation
   - Password policy guidance

4. **Performance Tests** (`test_performance.py`):
   - Concurrent VM checking (10, 50, 100 VMs)
   - Execution time metrics
   - Resource usage monitoring

5. **Security Tests** (`test_security.py`):
   - Credential protection in logs
   - Credential protection in reports
   - Secure connection protocols

6. **Error Handling Tests** (`test_error_handling.py`):
   - Unreachable VMs
   - Authentication failures
   - Command timeouts
   - Permission errors

## Test Inventory Format

Create a `test_inventory.json` file with your test VMs:

```json
{
  "vms": [
    {
      "vm_id": "test-win2022-domain",
      "display_name": "Windows Server 2022 (Domain)",
      "os_type": "windows",
      "os_distro": "windows",
      "env_type": "onprem",
      "host_or_ip": "192.168.1.100",
      "port": 5986,
      "auth_method": "password",
      "username": "testadmin",
      "password_or_key": "TestPass123!",
      "ntp_policy_group": "default",
      "av_product": "Windows Defender",
      "log_policy_group": "default"
    },
    {
      "vm_id": "test-ubuntu2204",
      "display_name": "Ubuntu 22.04 LTS",
      "os_type": "linux",
      "os_distro": "ubuntu",
      "env_type": "onprem",
      "host_or_ip": "192.168.1.101",
      "port": 22,
      "auth_method": "password",
      "username": "testuser",
      "password_or_key": "testpass",
      "sudo_password": "testpass",
      "ntp_policy_group": "default",
      "av_product": "ClamAV",
      "log_policy_group": "default"
    }
  ]
}
```

## Test Results

Test results are saved to:
- `test_results/system_test_report.html` - HTML test report
- `test_results/system_test_results.json` - JSON test results
- `test_results/system_test_log.txt` - Detailed test log

## Continuous Integration

For CI/CD integration, use the provided script:

```bash
# Run in CI environment
./tests/system/ci_system_tests.sh
```

## Notes

- System tests may take 30-60 minutes to complete
- Some tests may modify VM state (with remediation)
- Tests should be run in isolated test environment
- Ensure test VMs are properly configured before running
- Review test results and logs after completion
