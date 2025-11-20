# Design Document

## Overview

The VM Health Checker is a self-contained, cross-platform system health and security compliance verification tool. It operates in two modes: Remote Mode (checking multiple VMs from a controller) and Local Mode (checking the machine it runs on). The tool is designed to be deployed as a standalone executable without requiring runtime dependencies like Python or Node.js.

### Key Design Principles

1. **Self-Contained Deployment**: Single executable binary with no external runtime dependencies
2. **Dual Execution Mode**: Support both remote checking and local checking scenarios
3. **Modular Architecture**: Pluggable check modules and connection adapters
4. **Cross-Platform Support**: Works on Windows and Linux with OS-specific implementations
5. **Graceful Degradation**: Continue checking other VMs/checks even when individual checks fail
6. **Configuration-Driven**: Thresholds and policies configurable without code changes
7. **Interactive Remediation**: Optional automated fixes for certain compliance issues

### Technology Stack

- **Language**: Python 3.8+ - chosen for rapid development, rich ecosystem, and ease of maintenance
- **Packaging**: PyInstaller - creates self-contained executables with embedded Python interpreter
- **Configuration**: YAML for configuration files, CSV/JSON for VM inventory
- **Output Formats**: JSON (primary), CSV, Excel (via openpyxl)
- **Remote Protocols**: 
  - SSH: paramiko library
  - WinRM: pywinrm library
  - Azure: azure-mgmt-compute, azure-identity
  - AWS: boto3
- **Key Libraries**:
  - `paramiko`: SSH connections to Linux VMs
  - `pywinrm`: WinRM connections to Windows VMs
  - `pyyaml`: YAML configuration parsing
  - `openpyxl`: Excel report generation
  - `azure-mgmt-compute`, `azure-identity`: Azure VM management
  - `boto3`: AWS EC2 and SSM management
  - `psutil`: Local system resource monitoring

## Architecture

### High-Level Architecture

```mermaid
graph TB
    CLI[CLI Entry Point] --> Mode{Execution Mode?}
    Mode -->|Remote| Inventory[VM Inventory Loader]
    Mode -->|Local| LocalDetect[Local OS Detector]
    
    Inventory --> Scheduler[Check Scheduler]
    LocalDetect --> Scheduler
    
    Scheduler --> ConnMgr[Connection Manager]
    ConnMgr --> SSH[SSH Adapter]
    ConnMgr --> WinRM[WinRM Adapter]
    ConnMgr --> Azure[Azure Adapter]
    ConnMgr --> AWS[AWS Adapter]
    ConnMgr --> Local[Local Adapter]
    
    SSH --> CheckEngine[Check Engine]
    WinRM --> CheckEngine
    Azure --> CheckEngine
    AWS --> CheckEngine
    Local --> CheckEngine
    
    CheckEngine --> Checks[Check Modules]
    Checks --> CPU[CPU Check]
    Checks --> Memory[Memory Check]
    Checks --> Disk[Disk Check]
    Checks --> NTP[NTP Check]
    Checks --> AV[Antivirus Check]
    Checks --> Log[Log Retention Check]
    Checks --> SecUpdate[Security Update Check]
    Checks --> PwdPolicy[Password Policy Check]
    Checks --> AcctMgmt[Account Management Check]
    
    CheckEngine --> Reporter[Report Generator]
    Reporter --> JSON[JSON Output]
    Reporter --> CSV[CSV Output]
    Reporter --> Excel[Excel Output]
```

### Component Architecture

The system is organized into the following major components:

1. **CLI Layer**: Command-line interface and argument parsing
2. **Configuration Layer**: Configuration file loading and validation
3. **Inventory Layer**: VM inventory loading and parsing
4. **Connection Layer**: Abstract connection management with platform-specific adapters
5. **OS Abstraction Layer**: OS-specific command execution and data parsing
6. **Check Engine**: Orchestrates check execution and result collection
7. **Check Modules**: Individual compliance check implementations
8. **Remediation Layer**: Interactive remediation for specific checks
9. **Reporting Layer**: Result aggregation and output generation

## Components and Interfaces

### 1. CLI Entry Point

**Module**: `vmhealthcheck.cli`

**Responsibilities**:
- Parse command-line arguments using `argparse`
- Load configuration file
- Determine execution mode (Remote/Local)
- Initialize and start the appropriate workflow

**Key Classes**:
```python
@dataclass
class CLIConfig:
    mode: str  # "remote" or "local"
    inventory_file: str
    config_file: str
    output_dir: str
    output_formats: List[str]  # ["json", "csv", "excel"]
    enable_remediation: bool
    verbose: bool
```

### 2. Configuration Manager

**Module**: `vmhealthcheck.config`

**Responsibilities**:
- Load and parse YAML configuration file using `pyyaml`
- Provide default values for missing configuration
- Validate configuration values

**Key Classes**:
```python
@dataclass
class ThresholdConfig:
    cpu_usage_percent: float = 95.0
    memory_usage_percent: float = 95.0
    disk_usage_percent: float = 95.0
    av_definition_age_days: int = 3
    av_scan_age_days: int = 30
    security_update_age_days: int = 60
    log_retention_days: int = 180

@dataclass
class NTPConfig:
    approved_servers: List[str]
    pattern_matches: List[str]  # e.g., "IEDC*.iead.local"

@dataclass
class PasswordPolicyConfig:
    privileged_min_length: int = 12
    high_privilege_min_length: int = 8
    max_password_age_days: int = 90
    complexity_classes_required: int = 3

@dataclass
class TimeoutConfig:
    connection_timeout: int = 30
    command_timeout: int = 60
    vm_check_timeout: int = 600

@dataclass
class Config:
    thresholds: ThresholdConfig
    ntp_servers: NTPConfig
    password_policy: PasswordPolicyConfig
    timeouts: TimeoutConfig
```

### 3. VM Inventory Loader

**Module**: `vmhealthcheck.inventory`

**Responsibilities**:
- Load VM inventory from CSV or JSON files
- Validate inventory entries
- Provide VM list to scheduler

**Key Classes**:
```python
@dataclass
class VMEntry:
    vm_id: str
    display_name: str
    os_type: str  # "windows" or "linux"
    os_distro: str  # "ubuntu", "centos", "rocky", "redhat", "windows"
    env_type: str  # "onprem", "azure", "aws"
    host_or_ip: str
    port: int
    auth_method: str  # "password", "ssh_key", "domain_account", "managed_identity"
    username: str
    password_or_key: str
    ntp_policy_group: str
    av_product: str
    log_policy_group: str

class VMInventory:
    def __init__(self):
        self.vms: List[VMEntry] = []
    
    def load_from_csv(self, filepath: str) -> None:
        """Load VM inventory from CSV file"""
        pass
    
    def load_from_json(self, filepath: str) -> None:
        """Load VM inventory from JSON file"""
        pass
    
    def validate(self) -> List[str]:
        """Validate all VM entries and return list of errors"""
        pass
```

### 4. Connection Manager and Adapters

**Module**: `vmhealthcheck.connection`

**Responsibilities**:
- Abstract connection establishment to different VM types
- Execute commands on remote or local systems
- Handle authentication and error recovery

**Key Classes**:
```python
@dataclass
class CommandResult:
    stdout: str
    stderr: str
    exit_code: int
    error: Optional[Exception] = None

class ConnectionAdapter(ABC):
    @abstractmethod
    def connect(self, vm: VMEntry) -> None:
        """Establish connection to VM"""
        pass
    
    @abstractmethod
    def execute_command(self, cmd: str) -> CommandResult:
        """Execute command and return result"""
        pass
    
    @abstractmethod
    def disconnect(self) -> None:
        """Close connection"""
        pass
    
    @abstractmethod
    def is_local(self) -> bool:
        """Check if this is a local connection"""
        pass

# Implementations:
# - SSHAdapter: SSH connections to Linux VMs using paramiko
# - WinRMAdapter: WinRM/PowerShell Remoting to Windows VMs using pywinrm
# - AzureAdapter: Azure Run Command using azure-mgmt-compute
# - AWSAdapter: AWS SSM using boto3
# - LocalAdapter: Direct local command execution using subprocess
```

**Connection Adapter Implementations**:

- **SSHAdapter**: Uses `paramiko` library for SSH connections with key or password authentication
- **WinRMAdapter**: Uses `pywinrm` library for WinRM protocol with HTTPS
- **AzureAdapter**: Uses `azure-mgmt-compute` and `azure-identity` to execute Run Command
- **AWSAdapter**: Uses `boto3` to execute SSM commands via Systems Manager
- **LocalAdapter**: Uses `subprocess` module to run commands locally

### 5. OS Abstraction Layer

**Module**: `vmhealthcheck.osprobe`

**Responsibilities**:
- Provide OS-specific command generation
- Parse OS-specific command outputs
- Abstract differences between Linux distributions and Windows versions

**Key Classes**:
```python
@dataclass
class DiskPartition:
    mount_or_drive: str
    usage_percent: float

@dataclass
class AVInfo:
    product: str
    def_update_date: datetime
    last_full_scan_date: datetime

@dataclass
class LogRetentionInfo:
    system_log_days: int
    access_log_days: int

@dataclass
class PasswordPolicy:
    min_length: int
    max_age_days: int
    complexity_enabled: bool
    complexity_classes: int

@dataclass
class PasswordPolicyInfo:
    privileged_policy: PasswordPolicy
    high_priv_policy: PasswordPolicy

@dataclass
class AccountInfo:
    account_name: str
    type: str  # "built_in_privileged", "user_created_admin", "service_account"
    is_shared_suspected: bool
    last_logon: Optional[datetime]
    password_last_set: Optional[datetime]

class OSProbe(ABC):
    def __init__(self, connection: ConnectionAdapter):
        self.connection = connection
    
    @abstractmethod
    def get_cpu_usage(self) -> float:
        pass
    
    @abstractmethod
    def get_memory_usage(self) -> float:
        pass
    
    @abstractmethod
    def get_disk_usage(self) -> List[DiskPartition]:
        pass
    
    @abstractmethod
    def get_ntp_servers(self) -> List[str]:
        pass
    
    @abstractmethod
    def get_av_info(self) -> AVInfo:
        pass
    
    @abstractmethod
    def get_log_retention(self) -> LogRetentionInfo:
        pass
    
    @abstractmethod
    def get_last_security_update(self) -> datetime:
        pass
    
    @abstractmethod
    def get_password_policy(self) -> PasswordPolicyInfo:
        pass
    
    @abstractmethod
    def get_privileged_accounts(self) -> List[AccountInfo]:
        pass

# Implementations:
# - LinuxProbe: For Ubuntu, CentOS, Rocky, RHEL
# - WindowsProbe: For Windows Server
```

### 6. Check Engine

**Module**: `vmhealthcheck.checkengine`

**Responsibilities**:
- Orchestrate execution of all check modules
- Collect results from each check
- Handle check failures gracefully
- Coordinate with remediation layer when enabled

**Key Classes**:
```python
class CheckStatus(Enum):
    NORMAL = "NORMAL"
    ABNORMAL = "ABNORMAL"
    NOT_APPLICABLE = "NOT_APPLICABLE"

@dataclass
class CheckResult:
    check_name: str
    status: CheckStatus
    details: Dict[str, Any]
    message: str
    error: Optional[Exception] = None

class CheckEngine:
    def __init__(self, config: Config, connection: ConnectionAdapter, os_probe: OSProbe):
        self.config = config
        self.connection = connection
        self.os_probe = os_probe
        self.checks: List[CheckModule] = []
    
    def register_check(self, check: CheckModule) -> None:
        """Register a check module"""
        pass
    
    def run_all_checks(self) -> Dict[str, CheckResult]:
        """Execute all registered checks and return results"""
        pass
```

### 7. Check Modules

**Module**: `vmhealthcheck.checks`

**Responsibilities**:
- Implement individual compliance checks
- Return standardized check results
- Support remediation when applicable

**Key Classes**:
```python
@dataclass
class CheckContext:
    vm: VMEntry
    config: Config
    os_probe: OSProbe
    connection: ConnectionAdapter

class CheckModule(ABC):
    @abstractmethod
    def name(self) -> str:
        """Return check name"""
        pass
    
    @abstractmethod
    def execute(self, ctx: CheckContext) -> CheckResult:
        """Execute the check and return result"""
        pass
    
    def can_remediate(self) -> bool:
        """Check if this module supports remediation"""
        return False
    
    def remediate(self, ctx: CheckContext) -> None:
        """Perform remediation (if supported)"""
        raise NotImplementedError("Remediation not supported")

# Implementations:
# - CPUCheck
# - MemoryCheck
# - DiskCheck
# - NTPCheck
# - AntivirusCheck (with remediation)
# - LogRetentionCheck
# - SecurityUpdateCheck (with remediation)
# - PasswordPolicyCheck (with guidance)
# - AccountManagementCheck
```

**Check Module Implementations**:

#### CPUCheck
- Calls `OSProbe.GetCPUUsage()`
- Compares against threshold (default 95%)
- Returns NORMAL or ABNORMAL

#### MemoryCheck
- Calls `OSProbe.GetMemoryUsage()`
- Compares against threshold (default 95%)
- Returns NORMAL or ABNORMAL

#### DiskCheck
- Calls `OSProbe.GetDiskUsage()`
- Checks each partition against threshold (default 95%)
- Returns NORMAL if all partitions OK, ABNORMAL if any exceed threshold

#### NTPCheck
- Calls `OSProbe.GetNTPServers()`
- Matches against approved server list and patterns
- Returns NORMAL if at least one approved server found, ABNORMAL otherwise

#### AntivirusCheck
- Calls `OSProbe.GetAVInfo()`
- Checks definition update date (≤ 3 days)
- Checks last full scan date (≤ 30 days)
- Supports remediation: can trigger update and scan

#### LogRetentionCheck
- Calls `OSProbe.GetLogRetention()`
- Checks system and access log retention (≥ 180 days)
- Returns NORMAL or ABNORMAL

#### SecurityUpdateCheck
- Calls `OSProbe.GetLastSecurityUpdate()`
- Checks if update within 60 days
- Supports remediation: can trigger update installation

#### PasswordPolicyCheck
- Calls `OSProbe.GetPasswordPolicy()`
- Validates privileged account policy (≥12 chars, ≤90 days, 3/4 complexity)
- Validates high-privilege account policy (≥8 chars, ≤90 days, 3/4 complexity)
- Provides remediation guidance (not automated)

#### AccountManagementCheck
- Calls `OSProbe.GetPrivilegedAccounts()`
- Identifies shared accounts and accounts lacking unique identification
- Returns NORMAL or ABNORMAL with account details
- Notes that formal approval process requires manual review

### 8. Remediation Manager

**Module**: `vmhealthcheck.remediation`

**Responsibilities**:
- Prompt user for remediation actions
- Execute remediation commands
- Log remediation results

**Key Classes**:
```python
@dataclass
class RemediationAction:
    description: str
    command: str
    confirmation: str

class RemediationManager:
    def __init__(self, enabled: bool = False):
        self.enabled = enabled
    
    def prompt_and_remediate(
        self, 
        check: CheckModule, 
        ctx: CheckContext, 
        result: CheckResult
    ) -> Optional[Exception]:
        """Prompt user and execute remediation if confirmed"""
        pass
    
    def _prompt_user(self, message: str) -> bool:
        """Display prompt and get user confirmation"""
        pass
```

**Supported Remediations**:
- Antivirus definition update
- Antivirus full scan
- Security update installation
- Password policy guidance (manual steps)

### 9. Report Generator

**Module**: `vmhealthcheck.reporter`

**Responsibilities**:
- Aggregate check results from all VMs
- Generate summary statistics
- Export to multiple formats (JSON, CSV, Excel)

**Key Classes**:
```python
@dataclass
class VMCheckResult:
    vm_id: str
    display_name: str
    os_type: str
    os_distro: str
    env_type: str
    timestamp: datetime
    checks: Dict[str, CheckResult]

@dataclass
class CheckSummary:
    normal_count: int
    abnormal_count: int
    not_applicable_count: int

@dataclass
class SummaryReport:
    total_vms: int
    check_summary: Dict[str, CheckSummary]
    generated_at: datetime

class Reporter:
    def __init__(self):
        self.results: List[VMCheckResult] = []
    
    def add_result(self, result: VMCheckResult) -> None:
        """Add a VM check result"""
        pass
    
    def generate_summary(self) -> SummaryReport:
        """Generate summary statistics"""
        pass
    
    def generate_json(self, output_path: str) -> None:
        """Export results to JSON file"""
        pass
    
    def generate_csv(self, output_path: str) -> None:
        """Export results to CSV file"""
        pass
    
    def generate_excel(self, output_path: str) -> None:
        """Export results to Excel file using openpyxl"""
        pass
```

## Data Models

### VM Check Result (JSON Output)

```json
{
  "vm_id": "vm001",
  "display_name": "ERP DB Server",
  "os_type": "linux",
  "os_distro": "redhat",
  "env_type": "onprem",
  "timestamp": "2025-11-19T10:30:00Z",
  "checks": {
    "cpu_usage": {
      "status": "NORMAL",
      "cpu_usage_percent": 37.5,
      "detail": ""
    },
    "memory_usage": {
      "status": "NORMAL",
      "memory_usage_percent": 68.2,
      "detail": ""
    },
    "storage_capacity": {
      "status": "ABNORMAL",
      "disk_partitions": [
        {
          "mount_or_drive": "/",
          "usage_percent": 70.1,
          "status": "NORMAL"
        },
        {
          "mount_or_drive": "/data",
          "usage_percent": 96.3,
          "status": "ABNORMAL"
        }
      ],
      "detail": "Partition /data exceeds 95% threshold"
    },
    "ntp_configuration": {
      "status": "NORMAL",
      "ntp_configured_servers": [
        "NTP.iead.local",
        "watch.stdtime.gov.tw"
      ],
      "detail": ""
    },
    "antivirus": {
      "status": "ABNORMAL",
      "av_product": "ESET",
      "av_def_update_date": "2025-11-17",
      "av_last_full_scan_date": "2025-09-15",
      "av_def_status": "NORMAL",
      "av_scan_status": "ABNORMAL",
      "detail": "Full scan older than 30 days"
    },
    "log_retention": {
      "status": "NORMAL",
      "log_retention_days_system": 190,
      "log_retention_days_access": 200,
      "detail": ""
    },
    "security_updates": {
      "status": "NORMAL",
      "last_security_update_date": "2025-10-10",
      "detail": ""
    },
    "password_policy": {
      "status": "ABNORMAL",
      "password_policy_privileged": {
        "min_length": 10,
        "max_age_days": 90,
        "complexity_enabled": true,
        "complexity_classes_required": 3
      },
      "password_policy_high_privileged": {
        "min_length": 8,
        "max_age_days": 90,
        "complexity_enabled": true,
        "complexity_classes_required": 3
      },
      "detail": "Privileged account min length < 12",
      "remediation_guidance": "To fix: Set Group Policy > Computer Configuration > Windows Settings > Security Settings > Account Policies > Password Policy > Minimum password length to 12"
    },
    "account_management": {
      "status": "ABNORMAL",
      "privileged_accounts": [
        {
          "account_name": "Administrator",
          "type": "built_in_privileged",
          "is_shared_suspected": true,
          "last_logon_time": "2025-11-17T08:10:00Z",
          "password_last_set": "2025-08-01"
        }
      ],
      "detail": "Shared account suspected: Administrator. Please verify account usage and approval forms manually."
    }
  }
}
```

### Summary Report (JSON Output)

```json
{
  "total_vms": 50,
  "generated_at": "2025-11-19T10:35:00Z",
  "check_summary": {
    "cpu_usage": {
      "normal": 48,
      "abnormal": 2,
      "not_applicable": 0
    },
    "memory_usage": {
      "normal": 47,
      "abnormal": 3,
      "not_applicable": 0
    },
    "storage_capacity": {
      "normal": 45,
      "abnormal": 5,
      "not_applicable": 0
    },
    "ntp_configuration": {
      "normal": 42,
      "abnormal": 8,
      "not_applicable": 0
    },
    "antivirus": {
      "normal": 35,
      "abnormal": 10,
      "not_applicable": 5
    },
    "log_retention": {
      "normal": 40,
      "abnormal": 10,
      "not_applicable": 0
    },
    "security_updates": {
      "normal": 38,
      "abnormal": 12,
      "not_applicable": 0
    },
    "password_policy": {
      "normal": 30,
      "abnormal": 20,
      "not_applicable": 0
    },
    "account_management": {
      "normal": 25,
      "abnormal": 25,
      "not_applicable": 0
    }
  }
}
```

## Error Handling

### Error Categories

1. **Connection Errors**: VM unreachable, authentication failure
2. **Command Execution Errors**: Command timeout, permission denied
3. **Parsing Errors**: Unexpected command output format
4. **Configuration Errors**: Invalid configuration file, missing required fields

### Error Handling Strategy

1. **Graceful Degradation**: If one check fails, continue with remaining checks
2. **VM Isolation**: If one VM fails, continue checking other VMs
3. **Status Reporting**: Use NOT_APPLICABLE status for failed checks
4. **Error Logging**: Log all errors with context (VM ID, check name, error message)
5. **Timeout Protection**: All remote operations have configurable timeouts

### Error Response Flow

```mermaid
graph TD
    Start[Execute Check] --> Try{Try Execute}
    Try -->|Success| Return[Return Result]
    Try -->|Connection Error| LogConn[Log Connection Error]
    Try -->|Command Error| LogCmd[Log Command Error]
    Try -->|Parse Error| LogParse[Log Parse Error]
    Try -->|Timeout| LogTimeout[Log Timeout]
    
    LogConn --> NotApplicable[Set Status: NOT_APPLICABLE]
    LogCmd --> NotApplicable
    LogParse --> NotApplicable
    LogTimeout --> NotApplicable
    
    NotApplicable --> Return
    Return --> Next[Continue to Next Check/VM]
```

## Testing Strategy

### Unit Testing

**Scope**: Individual components and functions

**Approach**:
- Test each OSProbe implementation with mocked command outputs
- Test each CheckModule with mocked OSProbe responses
- Test configuration parsing with various valid/invalid inputs
- Test inventory loading with various CSV/JSON formats

**Tools**: 
- `pytest`: Test framework
- `pytest-mock`: Mocking library
- `pytest-cov`: Coverage reporting

**Coverage Target**: 70% code coverage minimum

### Integration Testing

**Scope**: Component interactions

**Approach**:
- Test ConnectionAdapter implementations with test VMs or containers
- Test end-to-end check execution on test VMs
- Test report generation with sample check results

**Tools**: 
- Docker containers for test VMs
- `pytest` with integration test markers

### System Testing

**Scope**: Full system behavior

**Approach**:
- Deploy to test environment with real VMs
- Execute full check cycle in both Remote and Local modes
- Verify output formats and content
- Test remediation workflows

**Test Environments**:
- Windows Server 2022 VM
- Ubuntu 22.04 VM
- CentOS 8 VM
- Rocky Linux 9 VM

### Manual Testing

**Scope**: User experience and edge cases

**Approach**:
- Test CLI usability
- Test interactive remediation prompts
- Test error messages and logging
- Test with various network conditions (slow, intermittent)

## Security Considerations

### Credential Management

1. **Storage**: Credentials in inventory file should be encrypted or use external credential stores
2. **Transmission**: Use HTTPS for WinRM, SSH keys preferred over passwords
3. **Memory**: Clear sensitive data from memory after use
4. **Logging**: Never log passwords or keys

### Least Privilege

1. **Execution**: Tool should run with minimum required privileges
2. **Remote Access**: Use read-only accounts where possible
3. **Remediation**: Require explicit user confirmation before making changes

### Audit Trail

1. **Logging**: Log all check executions with timestamps
2. **Remediation**: Log all remediation actions taken
3. **Access**: Log all VM connections and disconnections

## Performance Considerations

### Concurrency

- Execute checks on multiple VMs in parallel using `concurrent.futures.ThreadPoolExecutor`
- Execute independent checks on same VM in parallel where safe
- Configurable worker pool size for concurrent VM checking

### Timeouts

- Connection timeout: 30 seconds (configurable)
- Command execution timeout: 60 seconds (configurable)
- Overall check timeout per VM: 10 minutes (configurable)

### Resource Usage

- Limit concurrent VM checks to avoid overwhelming network/controller
- Stream large outputs instead of loading into memory
- Close connections promptly after use

## Deployment Architecture

### Build Process

```mermaid
graph LR
    Source[Python Source Code] --> PyInstaller[PyInstaller Build]
    PyInstaller --> WinBinary[vmhealthcheck.exe]
    PyInstaller --> LinuxBinary[vmhealthcheck]
    
    WinBinary --> WinPackage[Windows Package]
    LinuxBinary --> LinuxPackage[Linux Package]
    
    WinPackage --> Deploy[Deployment]
    LinuxPackage --> Deploy
```

**Build Commands**:
```bash
# Windows
pyinstaller --onefile --name vmhealthcheck --console main.py

# Linux
pyinstaller --onefile --name vmhealthcheck --console main.py
```

**PyInstaller Configuration** (vmhealthcheck.spec):
- Single file mode (`--onefile`)
- Include all required data files (config templates, etc.)
- Exclude unnecessary modules to reduce size
- Set appropriate console/windowed mode

### Deployment Scenarios

#### Scenario 1: Remote Mode from Management Server

```
[Management Server]
  ├── vmhealthcheck binary
  ├── config.yaml
  ├── inventory.csv
  └── output/
      ├── results_2025-11-19_103000.json
      ├── results_2025-11-19_103000.csv
      └── summary_2025-11-19_103000.json
```

#### Scenario 2: Local Mode on Isolated VM

```
[Isolated VM]
  ├── vmhealthcheck binary
  ├── config.yaml
  └── output/
      └── local_result_2025-11-19_103000.json
```

#### Scenario 3: CI/CD Pipeline

```
[GitLab Runner / Azure DevOps Agent]
  ├── vmhealthcheck binary (from artifact)
  ├── config.yaml (from repository)
  ├── inventory.csv (from repository or generated)
  └── Pipeline uploads results to artifact storage
```

## Future Enhancements

### Phase 2 Features

1. **Web Dashboard**: Real-time monitoring dashboard
2. **Alerting**: Email/Slack notifications for compliance violations
3. **Trend Analysis**: Historical compliance tracking
4. **Custom Checks**: Plugin system for organization-specific checks
5. **Credential Vault Integration**: HashiCorp Vault, Azure Key Vault integration
6. **Scheduled Execution**: Built-in scheduler for periodic checks
7. **Firewall Check**: Verify firewall rules and open ports
8. **Software Inventory**: Check installed software against whitelist/blacklist
9. **Certificate Expiry**: Check SSL/TLS certificate expiration dates
10. **Compliance Frameworks**: Map checks to CIS, NIST, ISO 27001 controls

### Scalability Improvements

1. **Distributed Execution**: Multiple controller nodes for large VM fleets
2. **Result Database**: Store results in database for querying and analysis
3. **API Server**: REST API for integration with other systems
4. **Agent Mode**: Lightweight agent on VMs for continuous monitoring

## Design Decisions and Rationales

### Why Python + PyInstaller?

- **Rapid Development**: Python's simplicity and rich ecosystem enable faster development
- **Self-Contained Deployment**: PyInstaller bundles Python interpreter and all dependencies into single executable
- **Rich Libraries**: Extensive libraries for SSH (paramiko), WinRM (pywinrm), cloud SDKs (boto3, azure-sdk)
- **Easy Maintenance**: Python code is easier to read, modify, and maintain
- **Cross-Platform**: PyInstaller supports both Windows and Linux
- **No Runtime Required**: End users don't need Python installed

### Trade-offs

- **Executable Size**: PyInstaller executables are larger (50-100MB) compared to compiled languages like Go (5-20MB)
- **Startup Time**: Slightly slower startup due to unpacking embedded Python interpreter
- **Performance**: Adequate for this use case; network I/O is the bottleneck, not Python execution speed

### Why Dual Mode (Remote/Local)?

- **Flexibility**: Some VMs may be network-isolated
- **Security**: Reduces attack surface for isolated systems
- **Reliability**: Local mode works even if network is down

### Why Plugin Architecture for Checks?

- **Extensibility**: Easy to add new checks without modifying core
- **Maintainability**: Each check is independent and testable
- **Customization**: Organizations can add custom checks

### Why Three-Status Model (NORMAL/ABNORMAL/NOT_APPLICABLE)?

- **Clarity**: Clear distinction between compliant, non-compliant, and unable to check
- **Reporting**: Enables accurate compliance percentage calculations
- **Troubleshooting**: NOT_APPLICABLE indicates technical issues vs. policy violations

### Why Interactive Remediation?

- **Safety**: Requires user confirmation before making changes
- **Flexibility**: Users can choose when to remediate
- **Audit**: User involvement creates accountability

## Project Structure

```
vmhealthcheck/
├── main.py                          # Entry point
├── vmhealthcheck/
│   ├── __init__.py
│   ├── cli.py                       # CLI argument parsing
│   ├── config.py                    # Configuration management
│   ├── inventory.py                 # VM inventory loader
│   ├── connection/
│   │   ├── __init__.py
│   │   ├── base.py                  # ConnectionAdapter base class
│   │   ├── ssh_adapter.py           # SSH implementation
│   │   ├── winrm_adapter.py         # WinRM implementation
│   │   ├── azure_adapter.py         # Azure implementation
│   │   ├── aws_adapter.py           # AWS implementation
│   │   └── local_adapter.py         # Local implementation
│   ├── osprobe/
│   │   ├── __init__.py
│   │   ├── base.py                  # OSProbe base class
│   │   ├── linux_probe.py           # Linux implementation
│   │   └── windows_probe.py         # Windows implementation
│   ├── checkengine.py               # Check orchestration
│   ├── checks/
│   │   ├── __init__.py
│   │   ├── base.py                  # CheckModule base class
│   │   ├── cpu_check.py
│   │   ├── memory_check.py
│   │   ├── disk_check.py
│   │   ├── ntp_check.py
│   │   ├── antivirus_check.py
│   │   ├── log_retention_check.py
│   │   ├── security_update_check.py
│   │   ├── password_policy_check.py
│   │   └── account_management_check.py
│   ├── remediation.py               # Remediation manager
│   └── reporter.py                  # Report generation
├── tests/
│   ├── __init__.py
│   ├── test_config.py
│   ├── test_inventory.py
│   ├── test_connection/
│   ├── test_osprobe/
│   ├── test_checks/
│   └── test_reporter.py
├── config/
│   └── default_config.yaml          # Default configuration template
├── requirements.txt                 # Python dependencies
├── requirements-dev.txt             # Development dependencies
├── vmhealthcheck.spec               # PyInstaller spec file
├── README.md
└── LICENSE
```

## Implementation Phases

### Phase 1: Core Framework (Weeks 1-2)
- Project structure setup
- CLI structure and argument parsing with `argparse`
- Configuration management with `pyyaml`
- Inventory loading (CSV/JSON)
- Connection adapters (SSH with `paramiko`, WinRM with `pywinrm`, Local with `subprocess`)
- OS abstraction layer (basic implementations)

### Phase 2: Check Modules (Weeks 3-4)
- Resource usage checks (CPU, Memory, Disk)
- NTP configuration check
- Antivirus check (ESET focus)
- Log retention check
- Security update check

### Phase 3: Advanced Checks (Week 5)
- Password policy check
- Account management check
- Remediation framework
- Interactive prompts

### Phase 4: Reporting and Polish (Week 6)
- Report generation (JSON, CSV with `csv`, Excel with `openpyxl`)
- Summary statistics
- Error handling improvements
- Logging setup
- Documentation

### Phase 5: Testing and Deployment (Week 7)
- Unit tests with `pytest`
- Integration tests
- System tests with test VMs
- PyInstaller configuration and build
- Build scripts for Windows and Linux
- Deployment documentation


### 10. Domain Membership Check

**Module**: `vmhealthcheck.checks.domain_join_check`

**Responsibilities**:
- Verify that VMs are properly joined to the corporate domain
- Support both Windows and Linux domain membership detection

**Implementation**:

```python
class DomainJoinCheck(CheckModule):
    def name(self) -> str:
        return "domain_membership"
    
    def execute(self, ctx: CheckContext) -> CheckResult:
        """Check if VM is domain-joined"""
        try:
            is_joined = ctx.os_probe.is_domain_joined()
            
            if is_joined:
                return CheckResult(
                    status=CheckStatus.NORMAL,
                    message="VM is domain-joined",
                    details={"domain_joined": True}
                )
            else:
                return CheckResult(
                    status=CheckStatus.ABNORMAL,
                    message="VM is not domain-joined",
                    details={"domain_joined": False}
                )
        except Exception as e:
            return CheckResult(
                status=CheckStatus.NOT_APPLICABLE,
                message=f"Failed to check domain membership: {str(e)}",
                details={}
            )
```

**OS-Specific Detection**:

- **Windows**: Uses `Get-WmiObject Win32_ComputerSystem` to check `PartOfDomain` property
- **Linux**: Checks for realm, sssd, or similar domain join mechanisms

### 11. Hostname Reporting

**Module**: `vmhealthcheck.osprobe.base`, `vmhealthcheck.reporter`

**Responsibilities**:
- Retrieve actual hostname from each VM
- Include hostname in report output

**Implementation**:

**OSProbe Enhancement**:
```python
class OSProbe(ABC):
    @abstractmethod
    def get_hostname(self) -> str:
        """Get system hostname"""
        pass
```

**LinuxProbe Implementation**:
```python
def get_hostname(self) -> str:
    """Get system hostname"""
    try:
        result = self.connection.execute_command("hostname")
        if result.exit_code == 0:
            return result.stdout.strip()
        else:
            return "unknown"
    except Exception as e:
        logger.error(f"Failed to get hostname: {e}")
        return "unknown"
```

**WindowsProbe Implementation**:
```python
def get_hostname(self) -> str:
    """Get system hostname"""
    try:
        result = self.connection.execute_command("hostname")
        if result.exit_code == 0:
            return result.stdout.strip()
        else:
            return "unknown"
    except Exception as e:
        logger.error(f"Failed to get hostname: {e}")
        return "unknown"
```

**VMCheckResult Enhancement**:
```python
@dataclass
class VMCheckResult:
    """Result of all checks for a single VM"""
    vm_id: str
    display_name: str
    hostname: str  # Added field
    os_type: str
    os_distro: str
    env_type: str
    timestamp: str
    checks: Dict
```

### 12. Linux Sudo Password Support

**Module**: `vmhealthcheck.sudo_helper`, `vmhealthcheck.inventory`

**Responsibilities**:
- Support sudo password authentication for Linux VMs
- Suppress sudo password prompts in output
- Handle sudo authentication failures gracefully

**Implementation**:

**Inventory Enhancement**:
```python
@dataclass
class VMEntry:
    vm_id: str
    display_name: str
    os_type: str
    os_distro: str
    env_type: str
    host_or_ip: str
    port: int
    auth_method: str
    username: str
    password_or_key: str
    ntp_policy_group: str
    av_product: str
    log_policy_group: str
    sudo_password: str = ""  # Added field
```

**Sudo Helper**:
```python
class SudoHelper:
    """Helper for executing commands with sudo on Linux"""
    
    @staticmethod
    def wrap_command(command: str, sudo_password: str = None) -> str:
        """Wrap command with sudo if password provided"""
        if not sudo_password:
            return command
        
        # Use echo to pipe password to sudo
        return f"echo '{sudo_password}' | sudo -S {command} 2>&1 | grep -v '\\[sudo\\] password'"
    
    @staticmethod
    def needs_sudo(command: str) -> bool:
        """Check if command likely needs sudo privileges"""
        sudo_commands = [
            'systemctl', 'journalctl', 'apt', 'yum', 'dnf',
            'zypper', 'rpm', 'dpkg', 'update-rc.d', 'chkconfig'
        ]
        return any(cmd in command for cmd in sudo_commands)
```

**Security Considerations**:
- Sudo passwords are never logged or displayed in output
- Password prompts are suppressed using grep filtering
- Passwords are stored in memory only during execution
- Inventory files containing sudo passwords should be protected with appropriate file permissions

### 13. Report Output Format Configuration

**Module**: `vmhealthcheck.cli`, `vmhealthcheck.reporter`

**Responsibilities**:
- Allow users to specify desired output formats
- Support JSON, CSV, and Excel formats
- Default to JSON-only output

**CLI Enhancement**:
```python
parser.add_argument(
    '--format',
    nargs='+',
    choices=['json', 'csv', 'excel'],
    default=['json'],
    help='Output format(s) (default: json)'
)
```

**Reporter Enhancement**:
```python
class Reporter:
    def generate_reports(self, output_dir: Path, formats: List[str]) -> Dict[str, Path]:
        """Generate reports in specified formats"""
        report_files = {}
        
        if 'json' in formats:
            json_file = self.generate_json(output_dir)
            report_files['json'] = json_file
        
        if 'csv' in formats:
            csv_file = self.generate_csv(output_dir)
            report_files['csv'] = csv_file
        
        if 'excel' in formats:
            excel_file = self.generate_excel(output_dir)
            report_files['excel'] = excel_file
        
        return report_files
```

**Design Rationale**:
- JSON is the default format as it preserves full data structure
- CSV and Excel are optional for users who prefer tabular formats
- Multiple formats can be generated simultaneously
- All formats contain the same data with consistent timestamps

## Data Models

### Enhanced VM Inventory Entry

```python
@dataclass
class VMEntry:
    vm_id: str                  # Unique identifier
    display_name: str           # Human-readable name
    os_type: str               # "windows" or "linux"
    os_distro: str             # e.g., "ubuntu", "centos", "windows"
    env_type: str              # "onprem", "azure", or "aws"
    host_or_ip: str            # IP address or hostname
    port: int                  # SSH/WinRM port
    auth_method: str           # "password" or "key"
    username: str              # Login username
    password_or_key: str       # Password or path to SSH key
    ntp_policy_group: str      # NTP policy group name
    av_product: str            # Expected antivirus product
    log_policy_group: str      # Log retention policy group
    sudo_password: str = ""    # Sudo password for Linux (optional)
```

### Enhanced VM Check Result

```python
@dataclass
class VMCheckResult:
    vm_id: str                 # VM identifier
    display_name: str          # VM display name
    hostname: str              # Actual hostname from VM
    os_type: str              # Operating system type
    os_distro: str            # OS distribution
    env_type: str             # Environment type
    timestamp: str            # Check execution timestamp
    checks: Dict              # Check results dictionary
```

## Error Handling

### Hostname Retrieval Failures

When hostname cannot be retrieved:
1. Log a warning message
2. Set hostname to "unknown"
3. Continue with other checks
4. Include "unknown" in report output

### Sudo Authentication Failures

When sudo authentication fails:
1. Log an error message with details
2. Mark affected checks as NOT_APPLICABLE
3. Continue with checks that don't require sudo
4. Include error details in check results

### Domain Membership Check Failures

When domain membership cannot be determined:
1. Log an error message
2. Return NOT_APPLICABLE status
3. Include error message in check details
4. Continue with other checks

## Security Considerations

### Sudo Password Handling

1. **Storage**: Sudo passwords are stored in the inventory file, which should be protected with appropriate file permissions (e.g., chmod 600)
2. **Transmission**: Passwords are transmitted over SSH encrypted connections only
3. **Logging**: Sudo passwords are never logged or displayed in any output
4. **Memory**: Passwords are kept in memory only during command execution
5. **Output Filtering**: Sudo password prompts are filtered from command output

### Inventory File Protection

The inventory file contains sensitive information:
- Connection credentials (passwords, SSH keys)
- Sudo passwords
- VM IP addresses and hostnames

**Recommendations**:
- Store inventory files outside version control
- Use file permissions to restrict access (chmod 600 on Linux, NTFS permissions on Windows)
- Consider encrypting inventory files at rest
- Use SSH keys instead of passwords when possible
- Rotate credentials regularly

## Testing Strategy

### Unit Tests for New Features

1. **Hostname Retrieval**:
   - Test successful hostname retrieval
   - Test hostname retrieval failure handling
   - Test "unknown" fallback behavior

2. **Sudo Password Support**:
   - Test command wrapping with sudo password
   - Test password prompt suppression
   - Test sudo authentication failure handling
   - Test commands that don't need sudo

3. **Domain Membership Check**:
   - Test Windows domain-joined detection
   - Test Linux domain-joined detection
   - Test non-domain-joined detection
   - Test detection failure handling

4. **Report Format Configuration**:
   - Test JSON-only output (default)
   - Test multiple format output
   - Test format validation
   - Test consistent data across formats

### Integration Tests

1. Test hostname retrieval from real VMs
2. Test sudo password authentication on Linux VMs
3. Test domain membership detection on domain-joined and standalone VMs
4. Test report generation in all formats with consistent data
