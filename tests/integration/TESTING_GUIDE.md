# Integration Testing Guide

## Overview

This guide provides comprehensive instructions for running integration tests for the VM Health Checker project.

## Prerequisites

### Required Software

1. **Python 3.8+** with pip
2. **pytest** and testing dependencies:
   ```bash
   pip install -r requirements-dev.txt
   ```

3. **Docker and Docker Compose** (for Docker-based tests):
   - Windows: Docker Desktop
   - Linux: Docker Engine + Docker Compose

### Optional Requirements

- **Real VMs** for full system testing:
  - Ubuntu 22.04 LTS
  - Windows Server 2022
  - CentOS 8 Stream
  - Rocky Linux 9

## Test Structure

```
tests/integration/
├── conftest.py                    # Pytest configuration
├── docker-compose.yml             # Docker test environment
├── README.md                      # Integration test overview
├── TESTING_GUIDE.md              # This file
├── test_end_to_end.py            # End-to-end execution tests
├── test_remote_mode.py           # Remote mode tests
├── test_docker_containers.py     # Docker container tests
├── test_domain_membership.py     # Domain membership tests
└── test_output_formats.py        # Output format tests
```

## Running Tests

### Quick Start

```bash
# Run all integration tests (excluding Docker tests)
python -m pytest tests/integration/ -v

# Run with coverage report
python -m pytest tests/integration/ --cov=vmhealthcheck --cov-report=html -v
```

### Docker-Based Tests

```bash
# 1. Start Docker containers
docker-compose -f tests/integration/docker-compose.yml up -d

# 2. Wait for containers to be ready
sleep 10

# 3. Run Docker tests
python -m pytest tests/integration/ --docker -v

# 4. Clean up
docker-compose -f tests/integration/docker-compose.yml down
```

### Test Categories

#### 1. End-to-End Tests
Tests complete check execution flow on local machine:

```bash
python -m pytest tests/integration/test_end_to_end.py -v
```

**Coverage:**
- Local mode execution
- Hostname retrieval
- Check engine error handling
- Report generation (JSON, CSV, Excel)
- Multiple output formats
- Data consistency

#### 2. Remote Mode Tests
Tests remote VM checking capabilities:

```bash
python -m pytest tests/integration/test_remote_mode.py -v
```

**Coverage:**
- SSH connections
- WinRM connections
- Concurrent VM checking
- Connection failure handling

#### 3. Docker Container Tests
Tests using Docker containers as simulated VMs:

```bash
# Requires Docker containers running
python -m pytest tests/integration/test_docker_containers.py --docker -v
```

**Coverage:**
- SSH connection to Ubuntu container
- Complete check execution on container
- Hostname retrieval from container
- Sudo password authentication
- Password not logged

#### 4. Domain Membership Tests
Tests domain join detection:

```bash
python -m pytest tests/integration/test_domain_membership.py -v
```

**Coverage:**
- Windows domain detection (real and mocked)
- Linux domain detection (realm/sssd)
- Workgroup detection
- Standalone machine detection
- Domain check in reports

#### 5. Output Format Tests
Tests report generation in multiple formats:

```bash
python -m pytest tests/integration/test_output_formats.py -v
```

**Coverage:**
- JSON format structure and content
- CSV format structure and content
- Excel format structure and content
- Data consistency across formats
- Hostname in all formats
- Domain membership in all formats
- Timestamp consistency

## Test Execution Options

### Verbosity Levels

```bash
# Minimal output
python -m pytest tests/integration/ -q

# Normal output
python -m pytest tests/integration/

# Verbose output
python -m pytest tests/integration/ -v

# Very verbose with stdout
python -m pytest tests/integration/ -vv -s
```

### Filtering Tests

```bash
# Run specific test file
python -m pytest tests/integration/test_output_formats.py

# Run specific test class
python -m pytest tests/integration/test_output_formats.py::TestMultipleOutputFormats

# Run specific test method
python -m pytest tests/integration/test_output_formats.py::TestMultipleOutputFormats::test_json_format_structure

# Run tests matching pattern
python -m pytest tests/integration/ -k "hostname"

# Run tests with specific marker
python -m pytest tests/integration/ -m "docker"

# Skip tests with specific marker
python -m pytest tests/integration/ -m "not docker"
```

### Debug Options

```bash
# Stop on first failure
python -m pytest tests/integration/ -x

# Show local variables on failure
python -m pytest tests/integration/ -l

# Enter debugger on failure
python -m pytest tests/integration/ --pdb

# Show print statements
python -m pytest tests/integration/ -s

# Show full traceback
python -m pytest tests/integration/ --tb=long
```

### Coverage Options

```bash
# Generate coverage report
python -m pytest tests/integration/ --cov=vmhealthcheck

# Generate HTML coverage report
python -m pytest tests/integration/ --cov=vmhealthcheck --cov-report=html

# Show missing lines
python -m pytest tests/integration/ --cov=vmhealthcheck --cov-report=term-missing

# Generate XML coverage report (for CI)
python -m pytest tests/integration/ --cov=vmhealthcheck --cov-report=xml
```

## Expected Test Results

### Test Summary

When all tests pass, you should see output similar to:

```
tests/integration/test_end_to_end.py::TestEndToEndExecution::test_local_mode_execution PASSED
tests/integration/test_end_to_end.py::TestEndToEndExecution::test_hostname_retrieval PASSED
tests/integration/test_end_to_end.py::TestEndToEndExecution::test_check_engine_error_handling PASSED
tests/integration/test_end_to_end.py::TestReportGeneration::test_json_report_generation PASSED
tests/integration/test_end_to_end.py::TestReportGeneration::test_csv_report_generation PASSED
tests/integration/test_end_to_end.py::TestReportGeneration::test_excel_report_generation PASSED
tests/integration/test_end_to_end.py::TestReportGeneration::test_multiple_format_generation PASSED
tests/integration/test_end_to_end.py::TestLocalModeIntegration::test_local_mode_with_real_checks PASSED
tests/integration/test_end_to_end.py::TestLocalModeIntegration::test_local_mode_hostname_in_report PASSED

========================= 9 passed in 15.23s =========================
```

### Coverage Target

Integration tests should achieve:
- **Line Coverage**: 60-70% (integration tests focus on component interaction)
- **Branch Coverage**: 50-60%

Combined with unit tests, total coverage should be 70%+.

## Troubleshooting

### Common Issues

#### 1. pytest not found

**Problem**: `pytest: command not found` or `No module named pytest`

**Solution**:
```bash
# Install pytest
pip install pytest pytest-cov pytest-mock

# Or install all dev dependencies
pip install -r requirements-dev.txt

# Verify installation
python -m pytest --version
```

#### 2. Docker containers not starting

**Problem**: Docker tests fail with connection errors

**Solution**:
```bash
# Check Docker is running
docker ps

# Check container logs
docker-compose -f tests/integration/docker-compose.yml logs

# Restart containers
docker-compose -f tests/integration/docker-compose.yml down
docker-compose -f tests/integration/docker-compose.yml up -d

# Wait longer for containers to start
sleep 15
```

#### 3. SSH connection refused

**Problem**: `Connection refused` when connecting to Docker containers

**Solution**:
```bash
# Verify container is running
docker ps | grep vmhealthcheck

# Check SSH service in container
docker exec vmhealthcheck-ubuntu-test ps aux | grep sshd

# Test SSH manually
ssh -p 2222 testuser@localhost
# Password: testpass

# Restart SSH service in container
docker exec vmhealthcheck-ubuntu-test service ssh restart
```

#### 4. Permission denied errors

**Problem**: Tests fail with permission errors on Linux

**Solution**:
```bash
# Run with sudo if needed
sudo python -m pytest tests/integration/ -v

# Or add user to docker group
sudo usermod -aG docker $USER
# Log out and back in
```

#### 5. Import errors

**Problem**: `ModuleNotFoundError: No module named 'vmhealthcheck'`

**Solution**:
```bash
# Install package in development mode
pip install -e .

# Or add to PYTHONPATH
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
```

#### 6. Slow test execution

**Problem**: Tests take too long to run

**Solution**:
```bash
# Run tests in parallel (requires pytest-xdist)
pip install pytest-xdist
python -m pytest tests/integration/ -n auto

# Run only fast tests
python -m pytest tests/integration/ -m "not slow"

# Skip Docker tests
python -m pytest tests/integration/ -m "not docker"
```

## CI/CD Integration

### GitHub Actions Example

```yaml
name: Integration Tests

on: [push, pull_request]

jobs:
  test:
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
    
    - name: Start Docker containers
      run: |
        docker-compose -f tests/integration/docker-compose.yml up -d
        sleep 15
    
    - name: Run integration tests
      run: |
        python -m pytest tests/integration/ --docker -v --cov=vmhealthcheck --cov-report=xml
    
    - name: Upload coverage
      uses: codecov/codecov-action@v2
      with:
        file: ./coverage.xml
    
    - name: Clean up
      if: always()
      run: |
        docker-compose -f tests/integration/docker-compose.yml down
```

### GitLab CI Example

```yaml
integration_tests:
  stage: test
  image: python:3.8
  services:
    - docker:dind
  before_script:
    - pip install -r requirements.txt
    - pip install -r requirements-dev.txt
    - docker-compose -f tests/integration/docker-compose.yml up -d
    - sleep 15
  script:
    - python -m pytest tests/integration/ --docker -v --cov=vmhealthcheck --cov-report=xml
  after_script:
    - docker-compose -f tests/integration/docker-compose.yml down
  coverage: '/TOTAL.*\s+(\d+%)$/'
  artifacts:
    reports:
      coverage_report:
        coverage_format: cobertura
        path: coverage.xml
```

## Best Practices

### 1. Test Isolation

- Each test should be independent
- Use fixtures for setup and teardown
- Clean up resources after tests
- Use temporary directories for output files

### 2. Test Data

- Use realistic but minimal test data
- Mock external dependencies when possible
- Use Docker containers for VM simulation
- Keep test execution time reasonable

### 3. Assertions

- Use specific assertions
- Include helpful error messages
- Test both success and failure cases
- Verify error handling

### 4. Documentation

- Document test purpose and coverage
- Include setup instructions
- Explain expected behavior
- Note any special requirements

## Next Steps

After integration tests pass:

1. **Run System Tests**: See `tests/SYSTEM_TESTING.md`
2. **Review Coverage**: Check coverage report for gaps
3. **Performance Testing**: Test with large VM inventories
4. **Security Testing**: Verify credential handling
5. **User Acceptance Testing**: Test with real environments

## Support

For issues or questions:
- Check troubleshooting section above
- Review test logs with `-v -s` flags
- Check Docker container logs
- Consult main README.md
- Review requirements and design documents
