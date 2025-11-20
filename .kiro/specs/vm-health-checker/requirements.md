# Requirements Document

## Introduction

The VM Health Checker is a system designed to periodically or manually check the health status and security configuration compliance of multiple virtual machines across different environments (On-Premises, Azure, AWS) and operating systems (Linux distributions and Windows Server). The system validates VMs against company policies and generates standardized compliance reports.

The system is designed to be deployed without requiring additional runtime dependencies (such as Python) and supports two execution modes: remote checking from a controller machine, and local checking when executed directly on the target VM.

## Glossary

- **VM Health Checker**: The system that performs health and security compliance checks on virtual machines
- **Controller**: The host machine that executes the health check tool (management server or CI/CD pipeline)
- **Target VM**: The virtual machine being checked for compliance
- **Connection Adapter**: An abstraction layer that handles connections to different VM environments
- **Check Module**: A component that performs a specific compliance check (e.g., NTP, antivirus, resource usage)
- **Privileged Account**: System accounts with elevated privileges requiring 12-character passwords
- **High-Privilege Account**: Accounts with elevated permissions requiring 8-character passwords
- **NTP Server**: Network Time Protocol server used for time synchronization
- **Compliance Status**: The result of a check indicating COMPLIANT, NON_COMPLIANT, or UNKNOWN
- **Remote Mode**: Execution mode where the VM Health Checker connects to Target VMs from a Controller machine
- **Local Mode**: Execution mode where the VM Health Checker executes directly on the Target VM being checked
- **Self-Contained Executable**: A binary that runs without requiring additional runtime dependencies or interpreters

## Requirements

### Requirement 1: VM Inventory Management

**User Story:** As a system administrator, I want to load VM inventory from a configuration file with connection credentials, so that I can specify which VMs to check and how to connect to them without modifying code.

#### Acceptance Criteria

1. WHEN the VM Health Checker starts in Remote Mode, THE VM Health Checker SHALL read VM inventory from a CSV or JSON file with UTF-8 encoding
2. THE VM Health Checker SHALL support the following VM inventory fields: vm_id, display_name, os_type, os_distro, env_type, host_or_ip, port, auth_method, username, password_or_key, ntp_policy_group, av_product, and log_policy_group
3. THE VM Health Checker SHALL store connection credentials including IP addresses, usernames, and passwords or SSH keys in the VM inventory file
4. IF a required field is missing from the inventory file, THEN THE VM Health Checker SHALL log an error message and skip that VM entry
5. THE VM Health Checker SHALL validate that os_type contains only "windows" or "linux" values
6. THE VM Health Checker SHALL validate that env_type contains only "onprem", "azure", or "aws" values
7. WHEN the VM Health Checker starts in Local Mode, THE VM Health Checker SHALL skip reading the VM inventory file and check only the local machine

### Requirement 2: Multi-Environment Connection Support

**User Story:** As a system administrator, I want to connect to VMs across different environments using appropriate protocols, so that I can check VMs regardless of where they are hosted.

#### Acceptance Criteria

1. WHEN the VM Health Checker runs in Remote Mode and connects to an On-Premises Windows VM, THE VM Health Checker SHALL establish connection via WinRM or PowerShell Remoting using HTTPS
2. WHEN the VM Health Checker runs in Remote Mode and connects to an On-Premises Linux VM, THE VM Health Checker SHALL establish connection via SSH protocol
3. WHEN the VM Health Checker runs in Remote Mode and connects to an Azure VM, THE VM Health Checker SHALL use Azure SDK or Azure CLI to retrieve VM information and optionally execute commands via Run Command
4. WHEN the VM Health Checker runs in Remote Mode and connects to an AWS VM, THE VM Health Checker SHALL use AWS SDK or CLI to retrieve EC2 information and optionally execute commands via Systems Manager SSM
5. WHEN the VM Health Checker runs in Local Mode, THE VM Health Checker SHALL execute all checks directly on the local machine without establishing remote connections
6. IF connection to a Target VM fails in Remote Mode, THEN THE VM Health Checker SHALL log the error and mark all checks for that VM as UNKNOWN

### Requirement 3: CPU Usage Monitoring

**User Story:** As a system administrator, I want to monitor CPU usage on VMs, so that I can identify CPU resource constraints.

#### Acceptance Criteria

1. THE VM Health Checker SHALL measure CPU usage percentage for each Target VM
2. WHEN CPU usage is less than 95%, THE VM Health Checker SHALL report CPU check result as NORMAL
3. IF CPU usage is greater than or equal to 95%, THEN THE VM Health Checker SHALL report CPU check result as ABNORMAL with the actual usage percentage
4. THE VM Health Checker SHALL include the measured CPU usage percentage in the check result details

### Requirement 4: Memory Usage Monitoring

**User Story:** As a system administrator, I want to monitor memory usage on VMs, so that I can identify memory resource constraints.

#### Acceptance Criteria

1. THE VM Health Checker SHALL measure memory usage percentage for each Target VM
2. WHEN memory usage is less than 95%, THE VM Health Checker SHALL report memory check result as NORMAL
3. IF memory usage is greater than or equal to 95%, THEN THE VM Health Checker SHALL report memory check result as ABNORMAL with the actual usage percentage
4. THE VM Health Checker SHALL include the measured memory usage percentage in the check result details

### Requirement 5: Storage Capacity Monitoring

**User Story:** As a system administrator, I want to monitor storage capacity usage on important directories and partitions, so that I can identify storage constraints.

#### Acceptance Criteria

1. THE VM Health Checker SHALL measure storage usage percentage for each mounted partition or drive on each Target VM
2. WHEN all monitored storage partitions have usage less than 95%, THE VM Health Checker SHALL report storage check result as NORMAL
3. IF any monitored storage partition has usage greater than or equal to 95%, THEN THE VM Health Checker SHALL report storage check result as ABNORMAL with details of affected partitions
4. THE VM Health Checker SHALL include partition or drive names and their usage percentages in the check result details

### Requirement 6: NTP Configuration Compliance

**User Story:** As a security administrator, I want to verify that VMs use approved NTP servers, so that time synchronization meets company policy announced on 2024/01/03.

#### Acceptance Criteria

1. THE VM Health Checker SHALL retrieve the list of configured NTP servers from each Target VM
2. THE VM Health Checker SHALL check if configured NTP servers include at least one of: "NTP.iead.local", servers matching pattern "IEDC*.iead.local", or "watch.stdtime.gov.tw"
3. WHEN at least one approved NTP server is configured, THE VM Health Checker SHALL report NTP check result as NORMAL
4. IF no approved NTP servers are configured, THEN THE VM Health Checker SHALL report NTP check result as ABNORMAL with details of configured servers
5. THE VM Health Checker SHALL support NTP configuration detection for both chrony and ntpd on Linux systems
6. THE VM Health Checker SHALL support NTP configuration detection using w32tm on Windows systems

### Requirement 7: Antivirus Definition and Scan Verification

**User Story:** As a security administrator, I want to verify that antivirus definitions are updated within 3 days and full scans are completed within 30 days, so that VMs are protected against malware threats.

#### Acceptance Criteria

1. THE VM Health Checker SHALL retrieve the antivirus definition database last successful update date from each Target VM
2. THE VM Health Checker SHALL retrieve the last completed full machine scan date from each Target VM
3. WHEN the antivirus definition update date is within 3 days of the current date AND the last full scan date is within 30 days of the current date, THE VM Health Checker SHALL report antivirus check result as NORMAL
4. IF the antivirus definition update date exceeds 3 days OR the last full scan date exceeds 30 days, THEN THE VM Health Checker SHALL report antivirus check result as ABNORMAL with specific details
5. THE VM Health Checker SHALL support ESET antivirus detection and verification as the default antivirus product
6. THE VM Health Checker SHALL support detection of other antivirus products including Windows Defender, TrendMicro, Symantec, and ClamAV when specified in VM inventory
7. IF no antivirus software is detected on a Target VM, THEN THE VM Health Checker SHALL report antivirus check result as NOT_APPLICABLE

### Requirement 8: Log Retention Policy Compliance

**User Story:** As a compliance officer, I want to verify that system logs and access logs are retained for at least 6 months, so that audit requirements are met.

#### Acceptance Criteria

1. THE VM Health Checker SHALL determine the log retention period in days for system logs that record hardware, software, and system problem information on each Target VM
2. THE VM Health Checker SHALL determine the log retention period in days for access logs that record login, logout, and daily execution activities on each Target VM
3. WHEN system log retention is 180 days or greater AND access log retention is 180 days or greater, THE VM Health Checker SHALL report log retention check result as NORMAL
4. IF system log retention is less than 180 days OR access log retention is less than 180 days, THEN THE VM Health Checker SHALL report log retention check result as ABNORMAL with specific retention values
5. THE VM Health Checker SHALL support log retention detection for rsyslog with logrotate configuration on Linux systems
6. THE VM Health Checker SHALL support log retention detection for Windows Event Viewer logs using PowerShell

### Requirement 9: Security Update Compliance

**User Story:** As a security administrator, I want to verify that VMs have security updates installed within 60 days according to company policy announced in odd-numbered months, so that known vulnerabilities are patched.

#### Acceptance Criteria

1. THE VM Health Checker SHALL retrieve the date of the most recent system security update installation from each Target VM
2. WHEN the last security update date is within 60 days of the current date, THE VM Health Checker SHALL report security update check result as NORMAL
3. IF the last security update date exceeds 60 days, THEN THE VM Health Checker SHALL report security update check result as ABNORMAL with the actual date
4. THE VM Health Checker SHALL support security update detection using yum/dnf history on RedHat-based Linux systems
5. THE VM Health Checker SHALL support security update detection using apt logs on Ubuntu systems
6. THE VM Health Checker SHALL support security update detection using Get-HotFix or Windows Update logs on Windows systems

### Requirement 10: Password Length and Periodic Update Policy

**User Story:** As a security administrator, I want to verify that privileged accounts use 12-character passwords, high-privilege accounts use 8-character passwords, both change passwords within 90 days, and all meet complexity requirements, so that account security is maintained.

#### Acceptance Criteria

1. THE VM Health Checker SHALL retrieve password policy settings for privileged accounts including minimum length, maximum age, and complexity requirements
2. THE VM Health Checker SHALL retrieve password policy settings for high-privilege accounts including minimum length, maximum age, and complexity requirements
3. THE VM Health Checker SHALL verify that password complexity requires at least 3 out of 4 character classes: uppercase letters, lowercase letters, numbers, and special characters
4. WHEN privileged account password policy has minimum length of 12 or greater, maximum age of 90 days or less, and complexity requiring 3 out of 4 character classes, THE VM Health Checker SHALL report privileged password policy as meeting requirements
5. WHEN high-privilege account password policy has minimum length of 8 or greater, maximum age of 90 days or less, and complexity requiring 3 out of 4 character classes, THE VM Health Checker SHALL report high-privilege password policy as meeting requirements
6. WHEN both privileged and high-privilege password policies meet their respective requirements, THE VM Health Checker SHALL report password policy check result as NORMAL
7. IF any password policy requirement is not met, THEN THE VM Health Checker SHALL report password policy check result as ABNORMAL with specific deficiencies
8. THE VM Health Checker SHALL support password policy detection from Active Directory Domain Policy and Fine-Grained Password Policy on Windows systems
9. THE VM Health Checker SHALL support password policy detection from PAM configuration and login.defs on Linux systems

### Requirement 11: Account Management Mechanism Verification

**User Story:** As a security administrator, I want to verify that system privileged accounts are not used for daily maintenance, AP accounts are separate from user login accounts, admin accounts are uniquely identifiable and not shared, and account changes follow formal approval processes, so that account management policies are enforced.

#### Acceptance Criteria

1. THE VM Health Checker SHALL retrieve a list of all privileged accounts from each Target VM
2. THE VM Health Checker SHALL classify each privileged account as built_in_privileged, user_created_admin, or service_account
3. THE VM Health Checker SHALL identify accounts suspected of being shared based on generic naming patterns such as "admin", "administrator", "sysadmin", or "itadmin"
4. THE VM Health Checker SHALL identify accounts that lack unique identification such as personal names in the account name or display name
5. THE VM Health Checker SHALL retrieve last logon time for each privileged account where available
6. THE VM Health Checker SHALL retrieve password last set date for each privileged account where available
7. WHEN no violations are detected in account naming and no shared accounts are suspected, THE VM Health Checker SHALL report account management check result as NORMAL
8. IF shared accounts are suspected OR accounts lack unique identification, THEN THE VM Health Checker SHALL report account management check result as ABNORMAL with details of suspected violations
9. THE VM Health Checker SHALL include a note that formal approval process verification (such as BPM forms for account additions, removals, and transfers) requires manual review
10. THE VM Health Checker SHALL support privileged account detection from Active Directory groups such as Domain Admins and Enterprise Admins on Windows systems
11. THE VM Health Checker SHALL support privileged account detection from UID 0 accounts and sudoers configuration on Linux systems

### Requirement 12: Standardized Reporting with Three-Status Output

**User Story:** As a system administrator, I want to receive standardized check results showing NORMAL, ABNORMAL, or NOT_APPLICABLE status for each of the nine checks, so that I can quickly identify compliance issues.

#### Acceptance Criteria

1. THE VM Health Checker SHALL generate output containing check results for each Target VM with exactly nine check categories: CPU usage, memory usage, storage capacity, NTP configuration, antivirus definition and scan, log retention, security updates, password policy, and account management
2. THE VM Health Checker SHALL report each check result using one of three statuses: NORMAL, ABNORMAL, or NOT_APPLICABLE
3. THE VM Health Checker SHALL use NORMAL status when a check meets all compliance requirements
4. THE VM Health Checker SHALL use ABNORMAL status when a check fails to meet one or more compliance requirements
5. THE VM Health Checker SHALL use NOT_APPLICABLE status when a check is not relevant or cannot be performed on a Target VM
6. THE VM Health Checker SHALL include the following information in each VM result: vm_id, display_name, os_type, os_distro, env_type, and status with details for each of the nine checks
7. THE VM Health Checker SHALL generate a summary report showing total counts of NORMAL, ABNORMAL, and NOT_APPLICABLE results for each check category across all VMs
8. THE VM Health Checker SHALL support exporting results to JSON, CSV, or Excel format
9. WHEN all checks complete, THE VM Health Checker SHALL write the output files to a configurable output directory
10. THE VM Health Checker SHALL include timestamps in output filenames to distinguish between multiple check runs

### Requirement 13: Error Handling and Resilience

**User Story:** As a system administrator, I want the health checker to handle errors gracefully, so that one failed VM check does not prevent checking other VMs.

#### Acceptance Criteria

1. WHEN a connection to a Target VM fails in Remote Mode, THE VM Health Checker SHALL log the error and continue checking remaining VMs
2. WHEN a specific check fails on a Target VM, THE VM Health Checker SHALL mark that check as NOT_APPLICABLE and continue with remaining checks
3. THE VM Health Checker SHALL include error messages in the check result detail field when checks fail
4. THE VM Health Checker SHALL complete execution and generate reports even if some VMs are unreachable
5. IF a command execution times out after a configurable timeout period, THEN THE VM Health Checker SHALL mark the check as NOT_APPLICABLE and log a timeout error

### Requirement 14: Configuration Management

**User Story:** As a system administrator, I want to configure check thresholds and policies without modifying code, so that I can adapt to changing requirements easily.

#### Acceptance Criteria

1. THE VM Health Checker SHALL read configuration settings from a YAML or JSON configuration file
2. THE VM Health Checker SHALL support configurable thresholds for: CPU usage percentage (default 95%), memory usage percentage (default 95%), disk usage percentage (default 95%), antivirus definition age in days (default 3), antivirus scan age in days (default 30), security update age in days (default 60), and log retention period in days (default 180)
3. THE VM Health Checker SHALL support configurable lists of approved NTP servers with defaults: "NTP.iead.local", "IEDC*.iead.local", and "watch.stdtime.gov.tw"
4. THE VM Health Checker SHALL support configurable password policy requirements: privileged account minimum length (default 12), high-privilege account minimum length (default 8), maximum password age (default 90 days), and complexity classes required (default 3 out of 4)
5. WHEN the configuration file is missing or invalid, THE VM Health Checker SHALL use default values and log a warning message

### Requirement 15: Self-Contained Deployment

**User Story:** As a system administrator, I want to deploy the health checker without installing additional runtime dependencies, so that I can run it in restricted environments.

#### Acceptance Criteria

1. THE VM Health Checker SHALL be distributed as a self-contained executable binary for Windows and Linux platforms
2. THE VM Health Checker SHALL NOT require Python, Node.js, or other runtime interpreters to be installed on the execution environment
3. THE VM Health Checker SHALL execute using only native operating system commands and built-in utilities available on target platforms
4. THE VM Health Checker SHALL include all necessary libraries and dependencies within the executable binary
5. WHEN executed on Windows systems, THE VM Health Checker SHALL use PowerShell and native Windows commands for all operations
6. WHEN executed on Linux systems, THE VM Health Checker SHALL use bash shell and standard Linux utilities for all operations

### Requirement 16: Dual Execution Mode Support

**User Story:** As a system administrator, I want to run the health checker either remotely from a controller or locally on isolated VMs, so that I can check VMs regardless of network accessibility.

#### Acceptance Criteria

1. THE VM Health Checker SHALL support a command-line flag to specify Remote Mode or Local Mode execution
2. WHEN executed in Remote Mode with a VM inventory file, THE VM Health Checker SHALL connect to and check all VMs listed in the inventory
3. WHEN executed in Local Mode, THE VM Health Checker SHALL check only the local machine and generate a single VM result
4. THE VM Health Checker SHALL detect the local operating system and execute appropriate checks when running in Local Mode
5. WHEN executed in Local Mode, THE VM Health Checker SHALL write results to a local output file that can be collected later
6. THE VM Health Checker SHALL use the same check logic and thresholds for both Remote Mode and Local Mode execution

### Requirement 17: Interactive Remediation for Antivirus Issues

**User Story:** As a system administrator, I want to optionally trigger antivirus definition updates and full scans when non-compliance is detected, so that I can remediate issues immediately.

#### Acceptance Criteria

1. WHEN the antivirus check result is ABNORMAL due to outdated virus definitions, THE VM Health Checker SHALL prompt the user asking whether to execute an antivirus definition update
2. WHEN the antivirus check result is ABNORMAL due to missing full scan, THE VM Health Checker SHALL prompt the user asking whether to execute a full machine scan
3. WHEN the user confirms to execute an antivirus definition update, THE VM Health Checker SHALL execute the appropriate update command for the detected antivirus product
4. WHEN the user confirms to execute a full scan, THE VM Health Checker SHALL execute the appropriate full scan command for the detected antivirus product
5. THE VM Health Checker SHALL support interactive remediation commands for ESET antivirus as the default product
6. THE VM Health Checker SHALL log the remediation action and its result in the check output
7. IF the user declines the remediation prompt, THEN THE VM Health Checker SHALL continue with remaining checks without modification

### Requirement 18: Interactive Remediation for Security Updates

**User Story:** As a system administrator, I want to optionally trigger security update installation when non-compliance is detected, so that I can remediate vulnerabilities immediately.

#### Acceptance Criteria

1. WHEN the security update check result is ABNORMAL, THE VM Health Checker SHALL prompt the user asking whether to execute security update installation
2. WHEN the user confirms to execute security updates, THE VM Health Checker SHALL execute the appropriate update command for the detected operating system
3. THE VM Health Checker SHALL support security update commands for Windows using Windows Update or WSUS
4. THE VM Health Checker SHALL support security update commands for Linux using yum, dnf, or apt depending on the distribution
5. THE VM Health Checker SHALL log the update action and its result in the check output
6. IF the user declines the remediation prompt, THEN THE VM Health Checker SHALL continue with remaining checks without modification

### Requirement 19: Password Policy Remediation Guidance

**User Story:** As a system administrator, I want to receive step-by-step instructions for correcting password policy settings when non-compliance is detected, so that I can manually remediate configuration issues.

#### Acceptance Criteria

1. WHEN the password policy check result is ABNORMAL, THE VM Health Checker SHALL generate detailed remediation steps specific to the detected operating system and configuration method
2. THE VM Health Checker SHALL include remediation steps for Windows Active Directory Domain Password Policy when applicable
3. THE VM Health Checker SHALL include remediation steps for Windows Fine-Grained Password Policy when applicable
4. THE VM Health Checker SHALL include remediation steps for Windows Local Security Policy when applicable
5. THE VM Health Checker SHALL include remediation steps for Linux PAM configuration files when applicable
6. THE VM Health Checker SHALL include remediation steps for Linux login.defs configuration when applicable
7. THE VM Health Checker SHALL include the specific commands or GUI steps required to change minimum password length, maximum password age, and complexity requirements to compliant values
8. THE VM Health Checker SHALL include the remediation guidance in the check result detail field and in the final report


### Requirement 20: VM Hostname Reporting

**User Story:** As a system administrator, I want to see the actual hostname of each VM in the report, so that I can verify VM identity and correlate with other systems.

#### Acceptance Criteria

1. THE VM Health Checker SHALL retrieve the actual hostname from each Target VM during the check process
2. THE VM Health Checker SHALL include the hostname field in the VM basic information section of the report
3. WHEN the hostname cannot be retrieved, THE VM Health Checker SHALL report "unknown" as the hostname value
4. THE VM Health Checker SHALL retrieve hostname using the "hostname" command on both Linux and Windows systems
5. THE VM Health Checker SHALL include the hostname in JSON, CSV, and Excel report formats

### Requirement 21: Linux Sudo Password Support

**User Story:** As a system administrator, I want to provide sudo passwords for Linux VMs that require elevated privileges, so that the health checker can execute privileged commands successfully.

#### Acceptance Criteria

1. THE VM Health Checker SHALL support an optional sudo_password field in the VM inventory for Linux VMs
2. WHEN a Linux VM requires sudo privileges for command execution, THE VM Health Checker SHALL use the provided sudo_password to execute commands with elevated privileges
3. THE VM Health Checker SHALL suppress sudo password prompts in command output to avoid cluttering logs
4. THE VM Health Checker SHALL handle sudo password authentication failures gracefully and log appropriate error messages
5. WHEN sudo_password is not provided for a Linux VM, THE VM Health Checker SHALL attempt to execute commands without sudo elevation
6. THE VM Health Checker SHALL never log or display sudo passwords in plain text in any output or log files

### Requirement 22: Domain Membership Verification

**User Story:** As a security administrator, I want to verify that VMs are properly joined to the corporate domain, so that I can ensure centralized authentication and policy management.

#### Acceptance Criteria

1. THE VM Health Checker SHALL check whether each Target VM is joined to a domain
2. WHEN a Windows VM is domain-joined, THE VM Health Checker SHALL report domain membership check result as NORMAL
3. WHEN a Linux VM is domain-joined via realm, sssd, or similar mechanism, THE VM Health Checker SHALL report domain membership check result as NORMAL
4. IF a VM is not domain-joined, THEN THE VM Health Checker SHALL report domain membership check result as ABNORMAL
5. THE VM Health Checker SHALL include domain membership status in the check result details
6. THE VM Health Checker SHALL use appropriate OS-specific commands to detect domain membership: Get-WmiObject Win32_ComputerSystem for Windows, and realm list or sssd status for Linux
7. THE VM Health Checker SHALL include the domain membership check in the standard compliance report

### Requirement 23: Report Output Format Configuration

**User Story:** As a system administrator, I want to control which report formats are generated, so that I can optimize output for my specific needs and reduce unnecessary file generation.

#### Acceptance Criteria

1. THE VM Health Checker SHALL support a command-line flag to specify desired output formats
2. THE VM Health Checker SHALL support the following output formats: JSON, CSV, and Excel
3. WHEN no output format is specified, THE VM Health Checker SHALL generate only JSON format reports by default
4. THE VM Health Checker SHALL allow multiple output formats to be specified simultaneously
5. THE VM Health Checker SHALL generate all requested output formats with consistent data and timestamps
6. THE VM Health Checker SHALL include the same VM information and check results in all output formats
