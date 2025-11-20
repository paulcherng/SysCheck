# Implementation Plan

- [x] 1. Set up project structure and development environment


  - Create Python project directory structure with main.py, vmhealthcheck package, tests, and config folders
  - Create requirements.txt with core dependencies: paramiko, pywinrm, pyyaml, openpyxl, boto3, azure-mgmt-compute, azure-identity, psutil
  - Create requirements-dev.txt with development dependencies: pytest, pytest-mock, pytest-cov, black, flake8
  - Create default_config.yaml template with default thresholds and policy settings
  - _Requirements: 14.1, 14.2, 14.3, 14.4, 14.5_

- [x] 2. Implement CLI and configuration management


  - [x] 2.1 Create CLI entry point with argparse


    - Implement main.py with command-line argument parsing for mode (remote/local), inventory file, config file, output directory, output formats, remediation flag, and verbose flag
    - Add help text and usage examples for all CLI arguments
    - _Requirements: 1.7, 16.1, 16.2_
  
  - [x] 2.2 Implement configuration loader


    - Create config.py with dataclasses for Config, ThresholdConfig, NTPConfig, PasswordPolicyConfig, and TimeoutConfig
    - Implement YAML configuration file loading with pyyaml
    - Implement default value fallback when configuration file is missing or incomplete
    - Implement configuration validation with error logging
    - _Requirements: 14.1, 14.2, 14.3, 14.4, 14.5_

- [x] 3. Implement VM inventory management


  - [x] 3.1 Create inventory data models


    - Create inventory.py with VMEntry dataclass containing all required fields
    - Implement VMInventory class with list of VMEntry objects
    - _Requirements: 1.2_
  
  - [x] 3.2 Implement CSV inventory loader

    - Implement load_from_csv method to read UTF-8 encoded CSV files
    - Parse CSV rows into VMEntry objects
    - _Requirements: 1.1, 1.2, 1.3_
  
  - [x] 3.3 Implement JSON inventory loader

    - Implement load_from_json method to read JSON files
    - Parse JSON objects into VMEntry objects
    - _Requirements: 1.1, 1.2, 1.3_
  
  - [x] 3.4 Implement inventory validation

    - Validate required fields are present (vm_id, os_type, env_type, host_or_ip)
    - Validate os_type is "windows" or "linux"
    - Validate env_type is "onprem", "azure", or "aws"
    - Log errors for invalid entries and skip them
    - _Requirements: 1.4, 1.5, 1.6_

- [x] 4. Implement connection adapters


  - [x] 4.1 Create connection adapter base class


    - Create connection/base.py with ConnectionAdapter abstract base class
    - Define CommandResult dataclass with stdout, stderr, exit_code, and error fields
    - Define abstract methods: connect, execute_command, disconnect, is_local
    - _Requirements: 2.5_
  
  - [x] 4.2 Implement SSH adapter for Linux VMs


    - Create connection/ssh_adapter.py using paramiko library
    - Implement SSH key and password authentication
    - Implement command execution with timeout handling
    - Implement connection cleanup and error handling
    - _Requirements: 2.2, 13.5_
  
  - [x] 4.3 Implement WinRM adapter for Windows VMs


    - Create connection/winrm_adapter.py using pywinrm library
    - Implement HTTPS WinRM connection with domain account or local admin authentication
    - Implement PowerShell command execution with timeout handling
    - Implement connection cleanup and error handling
    - _Requirements: 2.1, 13.5_
  
  - [x] 4.4 Implement local adapter for local mode


    - Create connection/local_adapter.py using subprocess module
    - Implement local command execution for both Windows (PowerShell) and Linux (bash)
    - Detect local OS type automatically
    - _Requirements: 2.5, 16.3, 16.4_
  
  - [x] 4.5 Implement Azure adapter


    - Create connection/azure_adapter.py using azure-mgmt-compute and azure-identity
    - Implement Azure Run Command execution
    - Implement VM information retrieval
    - _Requirements: 2.3_
  
  - [x] 4.6 Implement AWS adapter


    - Create connection/aws_adapter.py using boto3
    - Implement SSM command execution
    - Implement EC2 information retrieval
    - _Requirements: 2.4_

- [x] 5. Implement OS abstraction layer


  - [x] 5.1 Create OS probe base class



    - Create osprobe/base.py with OSProbe abstract base class
    - Define dataclasses: DiskPartition, AVInfo, LogRetentionInfo, PasswordPolicy, PasswordPolicyInfo, AccountInfo
    - Define abstract methods for all check data retrieval operations
    - _Requirements: All check requirements_
  
  - [x] 5.2 Implement Linux probe


    - Create osprobe/linux_probe.py with LinuxProbe class
    - Implement get_cpu_usage using top or /proc/stat parsing
    - Implement get_memory_usage using free or /proc/meminfo parsing
    - Implement get_disk_usage using df command parsing
    - Implement get_ntp_servers for chrony and ntpd configurations
    - Implement get_av_info for ClamAV and other Linux antivirus products
    - Implement get_log_retention for rsyslog/logrotate and journald configurations
    - Implement get_last_security_update for yum/dnf/apt history parsing
    - Implement get_password_policy for PAM and login.defs parsing
    - Implement get_privileged_accounts for UID 0 and sudoers parsing
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 4.1, 4.2, 5.1, 5.2, 5.3, 6.1, 6.2, 6.5, 7.1, 7.2, 7.6, 8.1, 8.2, 8.5, 9.1, 9.4, 9.5, 10.1, 10.2, 10.9, 11.1, 11.2, 11.11_
  
  - [x] 5.3 Implement Windows probe


    - Create osprobe/windows_probe.py with WindowsProbe class
    - Implement get_cpu_usage using PowerShell performance counters
    - Implement get_memory_usage using Get-CimInstance Win32_OperatingSystem
    - Implement get_disk_usage using Get-CimInstance Win32_LogicalDisk
    - Implement get_ntp_servers using w32tm command
    - Implement get_av_info for Windows Defender using Get-MpComputerStatus
    - Implement get_log_retention for Windows Event Viewer using PowerShell
    - Implement get_last_security_update using Get-HotFix
    - Implement get_password_policy for AD Domain Policy and Local Security Policy
    - Implement get_privileged_accounts for Domain Admins, Enterprise Admins, and Local Administrators
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 4.1, 4.2, 5.1, 5.2, 5.3, 6.1, 6.2, 6.6, 7.1, 7.2, 7.6, 8.1, 8.2, 8.6, 9.1, 9.6, 10.1, 10.2, 10.8, 11.1, 11.2, 11.10_
  
  - [x] 5.4 Add ESET antivirus support

    - Extend Linux and Windows probes to detect and query ESET antivirus
    - Parse ESET log files or use ESET CLI commands to retrieve definition update date and last scan date
    - _Requirements: 7.5_

- [x] 6. Implement check engine


  - [x] 6.1 Create check result data structures


    - Create checkengine.py with CheckStatus enum (NORMAL, ABNORMAL, NOT_APPLICABLE)
    - Create CheckResult dataclass with check_name, status, details, message, and error fields
    - _Requirements: 12.2, 12.3, 12.4, 12.5_
  
  - [x] 6.2 Implement check engine orchestration

    - Create CheckEngine class with config, connection, os_probe, and checks list
    - Implement register_check method to add check modules
    - Implement run_all_checks method to execute all checks and collect results
    - Implement graceful error handling to continue on check failures
    - _Requirements: 13.1, 13.2, 13.3, 13.4_

- [x] 7. Implement resource usage check modules


  - [x] 7.1 Create check module base class


    - Create checks/base.py with CheckModule abstract base class
    - Define CheckContext dataclass with vm, config, os_probe, and connection fields
    - Define abstract methods: name, execute, can_remediate, remediate
    - _Requirements: All check requirements_
  
  - [x] 7.2 Implement CPU usage check


    - Create checks/cpu_check.py with CPUCheck class
    - Call os_probe.get_cpu_usage and compare against threshold
    - Return NORMAL if < 95%, ABNORMAL if >= 95%
    - _Requirements: 3.1, 3.2, 3.3, 3.4_
  
  - [x] 7.3 Implement memory usage check


    - Create checks/memory_check.py with MemoryCheck class
    - Call os_probe.get_memory_usage and compare against threshold
    - Return NORMAL if < 95%, ABNORMAL if >= 95%
    - _Requirements: 4.1, 4.2, 4.3, 4.4_
  
  - [x] 7.4 Implement disk usage check


    - Create checks/disk_check.py with DiskCheck class
    - Call os_probe.get_disk_usage and check each partition against threshold
    - Return NORMAL if all < 95%, ABNORMAL if any >= 95%
    - _Requirements: 5.1, 5.2, 5.3, 5.4_

- [x] 8. Implement compliance check modules


  - [x] 8.1 Implement NTP configuration check


    - Create checks/ntp_check.py with NTPCheck class
    - Call os_probe.get_ntp_servers and match against approved servers list
    - Check for "NTP.iead.local", "IEDC*.iead.local" pattern, or "watch.stdtime.gov.tw"
    - Return NORMAL if at least one approved server found, ABNORMAL otherwise
    - _Requirements: 6.1, 6.2, 6.3, 6.4, 6.5, 6.6_
  
  - [x] 8.2 Implement antivirus check

    - Create checks/antivirus_check.py with AntivirusCheck class
    - Call os_probe.get_av_info to retrieve definition update date and last scan date
    - Check definition update within 3 days and last scan within 30 days
    - Return NORMAL if both compliant, ABNORMAL if either non-compliant, NOT_APPLICABLE if no AV detected
    - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5, 7.6, 7.7_
  
  - [x] 8.3 Implement log retention check


    - Create checks/log_retention_check.py with LogRetentionCheck class
    - Call os_probe.get_log_retention to retrieve system and access log retention periods
    - Check both >= 180 days
    - Return NORMAL if both compliant, ABNORMAL otherwise
    - _Requirements: 8.1, 8.2, 8.3, 8.4, 8.5, 8.6_
  
  - [x] 8.4 Implement security update check


    - Create checks/security_update_check.py with SecurityUpdateCheck class
    - Call os_probe.get_last_security_update to retrieve last update date
    - Check if within 60 days
    - Return NORMAL if compliant, ABNORMAL otherwise
    - _Requirements: 9.1, 9.2, 9.3, 9.4, 9.5, 9.6_
  
  - [x] 8.5 Implement password policy check


    - Create checks/password_policy_check.py with PasswordPolicyCheck class
    - Call os_probe.get_password_policy to retrieve privileged and high-privilege policies
    - Validate privileged: min_length >= 12, max_age <= 90, complexity 3/4
    - Validate high-privilege: min_length >= 8, max_age <= 90, complexity 3/4
    - Return NORMAL if both compliant, ABNORMAL with details otherwise
    - _Requirements: 10.1, 10.2, 10.3, 10.4, 10.5, 10.6, 10.7, 10.8, 10.9_
  
  - [x] 8.6 Implement account management check


    - Create checks/account_management_check.py with AccountManagementCheck class
    - Call os_probe.get_privileged_accounts to retrieve account list
    - Identify shared accounts (generic names like "admin", "administrator")
    - Identify accounts lacking unique identification
    - Return NORMAL if no violations, ABNORMAL with account details otherwise
    - Include note about manual approval process verification
    - _Requirements: 11.1, 11.2, 11.3, 11.4, 11.5, 11.6, 11.7, 11.8, 11.9, 11.10, 11.11_

- [x] 9. Implement remediation framework



  - [x] 9.1 Create remediation manager


    - Create remediation.py with RemediationManager class
    - Implement prompt_and_remediate method to display prompts and execute remediation
    - Implement _prompt_user method for user confirmation
    - _Requirements: 17.6, 18.5_
  
  - [x] 9.2 Add antivirus remediation


    - Extend AntivirusCheck to support can_remediate and remediate methods
    - Implement definition update command for ESET
    - Implement full scan command for ESET
    - Prompt user before executing remediation
    - _Requirements: 17.1, 17.2, 17.3, 17.4, 17.5, 17.7_
  
  - [x] 9.3 Add security update remediation

    - Extend SecurityUpdateCheck to support can_remediate and remediate methods
    - Implement update commands for Windows (Windows Update/WSUS) and Linux (yum/dnf/apt)
    - Prompt user before executing remediation
    - _Requirements: 18.1, 18.2, 18.3, 18.4, 18.6_
  
  - [x] 9.4 Add password policy remediation guidance

    - Extend PasswordPolicyCheck to generate detailed remediation steps
    - Include OS-specific instructions for Windows AD, FGPP, Local Policy, and Linux PAM/login.defs
    - Include specific commands or GUI steps to fix non-compliant settings
    - _Requirements: 19.1, 19.2, 19.3, 19.4, 19.5, 19.6, 19.7, 19.8_

- [x] 10. Implement reporting and output generation



  - [x] 10.1 Create report data structures

    - Create reporter.py with VMCheckResult, CheckSummary, and SummaryReport dataclasses
    - Implement Reporter class with results list
    - _Requirements: 12.1, 12.6, 12.7_
  
  - [x] 10.2 Implement result aggregation

    - Implement add_result method to collect VM check results
    - Implement generate_summary method to calculate statistics across all VMs
    - _Requirements: 12.7_
  
  - [x] 10.3 Implement JSON output

    - Implement generate_json method to export results to JSON file
    - Include individual VM results and summary report
    - Add timestamp to filename
    - _Requirements: 12.8, 12.9, 12.10_
  
  - [x] 10.4 Implement CSV output

    - Implement generate_csv method to export results to CSV file
    - Flatten nested check results into CSV rows
    - Add timestamp to filename
    - _Requirements: 12.8, 12.9, 12.10_
  
  - [x] 10.5 Implement Excel output

    - Implement generate_excel method using openpyxl library
    - Create separate sheets for summary and detailed results
    - Add formatting and conditional formatting for status colors
    - Add timestamp to filename
    - _Requirements: 12.8, 12.9, 12.10_

- [x] 11. Implement main workflow and orchestration





  - [x] 11.1 Implement remote mode workflow

    - Load VM inventory from file
    - Create connection adapter for each VM based on env_type and os_type
    - Create OS probe for each VM
    - Execute all checks for each VM using ThreadPoolExecutor for concurrency
    - Collect results and generate reports
    - _Requirements: 1.1, 2.1, 2.2, 2.3, 2.4, 16.2_
  
  - [x] 11.2 Implement local mode workflow

    - Detect local OS type automatically
    - Create local connection adapter
    - Create appropriate OS probe
    - Execute all checks on local machine
    - Generate single VM result file
    - _Requirements: 1.7, 2.5, 16.3, 16.4, 16.5_
  
  - [x] 11.3 Implement error handling and logging


    - Set up Python logging with configurable verbosity
    - Log all connection attempts, check executions, and errors
    - Ensure sensitive data (passwords, keys) is never logged
    - _Requirements: 13.1, 13.2, 13.3, 13.4, 13.5_
  
  - [x] 11.4 Integrate remediation into workflow

    - After each check, if remediation is enabled and check failed, prompt for remediation
    - Log all remediation actions and results
    - _Requirements: 17.6, 18.5_

- [x] 12. Build and packaging with PyInstaller


  - [x] 12.1 Create PyInstaller spec file


    - Create vmhealthcheck.spec with single-file configuration
    - Include default_config.yaml as data file
    - Exclude unnecessary modules to reduce executable size
    - Configure for both Windows and Linux builds
    - _Requirements: 15.1, 15.2, 15.3, 15.4_

  

  - [x] 12.2 Create build scripts

    - Create build_windows.bat for Windows executable build
    - Create build_linux.sh for Linux executable build
    - Test executables on clean systems without Python installed
    - _Requirements: 15.1, 15.2, 15.5, 15.6_
  
  - [x] 12.3 Create deployment documentation


    - Document how to run the executable in remote mode with inventory file
    - Document how to run the executable in local mode
    - Document configuration file format and options
    - Document output file formats and locations
    - _Requirements: 16.1, 16.2, 16.3, 16.6_

- [x] 13. Testing and quality assurance

  - [x] 13.1 Write unit tests for core components
    - Test configuration loading with valid and invalid YAML files
    - Test inventory loading with valid and invalid CSV/JSON files
    - Test connection adapters with mocked command outputs
    - Test OS probes with mocked command results
    - Test check modules with mocked OS probe responses
    - Test reporter with sample check results
    - _Requirements: All requirements_
  
  - [x] 13.2 Add get_hostname to OSProbe base class
    - Add abstract method get_hostname() to OSProbe base class in osprobe/base.py
    - Ensure LinuxProbe and WindowsProbe implementations are properly defined as concrete implementations
    - _Requirements: 20.1, 20.2, 20.3, 20.4, 20.5_
  
  - [x] 13.3 Write integration tests
    - Test end-to-end check execution on Docker test containers
    - Test remote mode with test VMs
    - Test local mode on development machine
    - Test report generation with real check results
    - Test hostname retrieval from VMs
    - Test sudo password authentication on Linux VMs
    - Test domain membership detection
    - Test multiple output format generation
    - _Requirements: All requirements_
  
  - [x] 13.4 Perform system testing




    - Deploy to test environment with Windows Server 2022, Ubuntu 22.04, CentOS 8, and Rocky Linux 9 VMs
    - Execute full check cycle in both modes
    - Verify all output formats
    - Test remediation workflows
    - Test error handling with unreachable VMs and failed checks
    - Test domain join check on domain-joined and standalone VMs
    - Test hostname reporting in all output formats
    - Test concurrent VM checking with 10, 50, and 100 VMs
    - Verify credential security (passwords not in logs/reports)
    - Test performance and execution time metrics
    - _Requirements: All requirements_
