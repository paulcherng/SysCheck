"""
VM inventory management
"""
import csv
import json
import logging
from dataclasses import dataclass
from typing import List
from pathlib import Path


logger = logging.getLogger(__name__)


@dataclass
class VMEntry:
    """VM inventory entry"""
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
    sudo_password: str = ""  # Optional: sudo password for Linux remediation


class VMInventory:
    """VM inventory loader and validator"""
    
    def __init__(self):
        self.vms: List[VMEntry] = []
    
    def load_from_csv(self, filepath: str) -> None:
        """
        Load VM inventory from CSV file
        
        Args:
            filepath: Path to CSV file
            
        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If CSV format is invalid
        """
        file_path = Path(filepath)
        
        if not file_path.exists():
            raise FileNotFoundError(f"Inventory file not found: {filepath}")
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                
                for row_num, row in enumerate(reader, start=2):  # Start at 2 (header is row 1)
                    try:
                        vm_entry = VMEntry(
                            vm_id=row.get('vm_id', '').strip(),
                            display_name=row.get('display_name', '').strip(),
                            os_type=row.get('os_type', '').strip().lower(),
                            os_distro=row.get('os_distro', '').strip().lower(),
                            env_type=row.get('env_type', '').strip().lower(),
                            host_or_ip=row.get('host_or_ip', '').strip(),
                            port=int(row.get('port', 0)),
                            auth_method=row.get('auth_method', '').strip().lower(),
                            username=row.get('username', '').strip(),
                            password_or_key=row.get('password_or_key', '').strip(),
                            ntp_policy_group=row.get('ntp_policy_group', 'default').strip(),
                            av_product=row.get('av_product', '').strip().lower(),
                            log_policy_group=row.get('log_policy_group', 'default').strip(),
                            sudo_password=row.get('sudo_password', '').strip()
                        )
                        self.vms.append(vm_entry)
                    except (ValueError, KeyError) as e:
                        logger.error(f"Error parsing CSV row {row_num}: {e}")
                        continue
            
            logger.info(f"Loaded {len(self.vms)} VM entries from {filepath}")
            
        except Exception as e:
            logger.error(f"Failed to load CSV inventory from {filepath}: {e}")
            raise ValueError(f"Invalid CSV format: {e}")
    
    def load_from_json(self, filepath: str) -> None:
        """
        Load VM inventory from JSON file
        
        Args:
            filepath: Path to JSON file
            
        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If JSON format is invalid
        """
        file_path = Path(filepath)
        
        if not file_path.exists():
            raise FileNotFoundError(f"Inventory file not found: {filepath}")
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            if not isinstance(data, list):
                raise ValueError("JSON must contain an array of VM entries")
            
            for idx, vm_data in enumerate(data):
                try:
                    vm_entry = VMEntry(
                        vm_id=vm_data.get('vm_id', '').strip(),
                        display_name=vm_data.get('display_name', '').strip(),
                        os_type=vm_data.get('os_type', '').strip().lower(),
                        os_distro=vm_data.get('os_distro', '').strip().lower(),
                        env_type=vm_data.get('env_type', '').strip().lower(),
                        host_or_ip=vm_data.get('host_or_ip', '').strip(),
                        port=int(vm_data.get('port', 0)),
                        auth_method=vm_data.get('auth_method', '').strip().lower(),
                        username=vm_data.get('username', '').strip(),
                        password_or_key=vm_data.get('password_or_key', '').strip(),
                        ntp_policy_group=vm_data.get('ntp_policy_group', 'default').strip(),
                        av_product=vm_data.get('av_product', '').strip().lower(),
                        log_policy_group=vm_data.get('log_policy_group', 'default').strip(),
                        sudo_password=vm_data.get('sudo_password', '').strip()
                    )
                    self.vms.append(vm_entry)
                except (ValueError, KeyError) as e:
                    logger.error(f"Error parsing JSON entry {idx}: {e}")
                    continue
            
            logger.info(f"Loaded {len(self.vms)} VM entries from {filepath}")
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON inventory from {filepath}: {e}")
            raise ValueError(f"Invalid JSON format: {e}")
        except Exception as e:
            logger.error(f"Failed to load JSON inventory from {filepath}: {e}")
            raise ValueError(f"Error loading JSON: {e}")
    
    def validate(self) -> List[str]:
        """
        Validate all VM entries and return list of errors
        
        Returns:
            List of validation error messages (empty if all valid)
        """
        errors = []
        valid_vms = []
        
        for vm in self.vms:
            vm_errors = self._validate_vm_entry(vm)
            if vm_errors:
                error_msg = f"VM '{vm.vm_id}': {', '.join(vm_errors)}"
                errors.append(error_msg)
                logger.error(error_msg)
            else:
                valid_vms.append(vm)
        
        # Update VMs list to only include valid entries
        self.vms = valid_vms
        
        if errors:
            logger.warning(f"Skipped {len(errors)} invalid VM entries")
        
        return errors
    
    def _validate_vm_entry(self, vm: VMEntry) -> List[str]:
        """
        Validate a single VM entry
        
        Args:
            vm: VM entry to validate
            
        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []
        
        # Check required fields
        if not vm.vm_id:
            errors.append("vm_id is required")
        if not vm.os_type:
            errors.append("os_type is required")
        if not vm.env_type:
            errors.append("env_type is required")
        if not vm.host_or_ip:
            errors.append("host_or_ip is required")
        
        # Validate os_type
        if vm.os_type and vm.os_type not in ['windows', 'linux']:
            errors.append(f"os_type must be 'windows' or 'linux', got '{vm.os_type}'")
        
        # Validate env_type
        if vm.env_type and vm.env_type not in ['onprem', 'azure', 'aws']:
            errors.append(f"env_type must be 'onprem', 'azure', or 'aws', got '{vm.env_type}'")
        
        # Validate port
        if vm.port and not (1 <= vm.port <= 65535):
            errors.append(f"port must be between 1 and 65535, got {vm.port}")
        
        return errors
