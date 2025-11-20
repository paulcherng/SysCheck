# VM Health Checker

A cross-platform system health and security compliance verification tool for virtual machines.

## Features

- **Dual Execution Mode**: Remote checking from controller or local checking on isolated VMs
- **Multi-Environment Support**: On-Premises, Azure, and AWS
- **Cross-Platform**: Windows Server and Linux (Ubuntu, CentOS, Rocky, RHEL)
- **Comprehensive Checks**: CPU, Memory, Disk, NTP, Antivirus, Log Retention, Security Updates, Password Policy, Account Management
- **Self-Contained**: Single executable with no runtime dependencies
- **Interactive Remediation**: Optional automated fixes for certain compliance issues

## Installation

### Development Setup

```bash
# Install dependencies
pip install -r requirements-dev.txt
```

### Building Executable

```bash
# Windows
pyinstaller --onefile --name vmhealthcheck --console main.py

# Linux
pyinstaller --onefile --name vmhealthcheck --console main.py
```

## Usage

### Remote Mode

```bash
vmhealthcheck --mode remote --inventory inventory.csv --config config.yaml --output ./output
```

### Local Mode

```bash
vmhealthcheck --mode local --config config.yaml --output ./output
```

## Documentation

- **[Quick Start Guide](QUICKSTART.md)** - Get started quickly with basic usage
- **[Inventory Configuration Guide](INVENTORY_GUIDE.md)** - Complete guide for configuring VM inventory
- **[Deployment Guide](DEPLOYMENT.md)** - Building and deploying the tool
- **[Project Structure](PROJECT_STRUCTURE.md)** - Understanding the codebase

## Configuration

See `config/default_config.yaml` for configuration options.

For detailed information on configuring the VM inventory file, see **[INVENTORY_GUIDE.md](INVENTORY_GUIDE.md)**.

### Inventory File Format

The inventory file (JSON or CSV) should include the following fields:

- `vm_id`: Unique identifier for the VM
- `display_name`: Human-readable name
- `os_type`: "linux" or "windows"
- `os_distro`: Distribution name (ubuntu, centos, rocky, redhat, windows)
- `env_type`: "onprem", "azure", or "aws"
- `host_or_ip`: Hostname or IP address
- `port`: SSH (22) or WinRM (5986) port
- `auth_method`: "password", "ssh_key", "domain_account", or "managed_identity"
- `username`: Login username
- `password_or_key`: Password or path to SSH key file
- `ntp_policy_group`: NTP policy group name (default: "default")
- `av_product`: Antivirus product name (clamav, eset, defender)
- `log_policy_group`: Log retention policy group (default: "default")
- `sudo_password`: (Optional) Sudo password for Linux remediation tasks

**Note**: For Linux VMs, if you want to enable automatic remediation without manual password prompts, add the `sudo_password` field to your inventory. This password will be used for privileged operations like NTP configuration, log retention updates, antivirus updates, etc.

Example JSON inventory:
```json
[
  {
    "vm_id": "vm001",
    "display_name": "Web Server 01",
    "os_type": "linux",
    "os_distro": "ubuntu",
    "env_type": "onprem",
    "host_or_ip": "192.168.1.10",
    "port": 22,
    "auth_method": "ssh_key",
    "username": "admin",
    "password_or_key": "/path/to/key.pem",
    "ntp_policy_group": "default",
    "av_product": "clamav",
    "log_policy_group": "default",
    "sudo_password": "your_sudo_password"
  }
]
```

### Remediation with Sudo Password

When the `--remediation` flag is enabled and a `sudo_password` is provided in the inventory:

1. The tool will automatically use the sudo password for privileged operations
2. No manual password prompts will appear during remediation
3. All sudo commands will be executed with the `-S` flag to read password from stdin

If `sudo_password` is not provided, the tool will attempt to use `sudo` without a password (requires NOPASSWD configuration in sudoers).

## License

Proprietary
