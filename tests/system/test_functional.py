"""
Functional system tests for VM Health Checker.

Tests remote mode, local mode, and all check modules on real VMs.
"""

import json
import logging
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, Any


class FunctionalTests:
    """Functional system tests."""
    
    def __init__(self, inventory: Dict[str, Any], output_dir: Path, verbose: bool = False):
        self.inventory = inventory
        self.output_dir = output_dir
        self.verbose = verbose
        self.logger = logging.getLogger(__name__)
        
        # Path to vmhealthcheck executable
        self.executable = self._find_executable()
    
    def _find_executable(self) -> str:
        """Find the vmhealthcheck executable."""
        # Try common locations
        candidates = [
            'vmhealthcheck.exe',
            'vmhealthcheck',
            'dist/vmhealthcheck.exe',
            'dist/vmhealthcheck',
            'python main.py'
        ]
        
        for candidate in candidates:
            if ' ' in candidate:
                # Python command
                return candidate
            elif Path(candidate).exists():
                return str(Path(candidate).absolute())
        
        # Default to python main.py
        return 'python main.py'
    
    def _run_command(self, args: list) -> subprocess.CompletedProcess:
        """Run vmhealthcheck command."""
        if self.executable.startswith('python'):
            cmd = self.executable.split() + args
        else:
            cmd = [self.executable] + args
        
        self.logger.debug(f"Running command: {' '.join(cmd)}")
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=600  # 10 minute timeout
        )
        
        if self.verbose:
            self.logger.debug(f"STDOUT: {result.stdout}")
            if result.stderr:
                self.logger.debug(f"STDERR: {result.stderr}")
        
        return result
    
    def test_remote_mode_all_vms(self):
        """Test remote mode checking all VMs in inventory."""
        self.logger.info("Testing remote mode with all VMs")
        
        # Create temporary inventory file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(self.inventory, f)
            inventory_file = f.name
        
        try:
            # Run health check
            output_dir = self.output_dir / 'functional_remote_all'
            output_dir.mkdir(exist_ok=True)
            
            result = self._run_command([
                '--mode', 'remote',
                '--inventory', inventory_file,
                '--output', str(output_dir),
                '--format', 'json'
            ])
            
            assert result.returncode == 0, f"Command failed with return code {result.returncode}"
            
            # Verify output files exist
            json_files = list(output_dir.glob('results_*.json'))
            assert len(json_files) > 0, "No JSON output files generated"
            
            # Load and verify results
            with open(json_files[0], 'r') as f:
                results = json.load(f)
            
            # Verify all VMs were checked
            vm_count = len(self.inventory.get('vms', []))
            assert 'vms' in results, "Results missing 'vms' key"
            assert len(results['vms']) == vm_count, f"Expected {vm_count} VMs, got {len(results['vms'])}"
            
            # Verify each VM has all required checks
            required_checks = [
                'cpu_usage', 'memory_usage', 'storage_capacity',
                'ntp_configuration', 'antivirus', 'log_retention',
                'security_updates', 'password_policy', 'account_management',
                'domain_membership'
            ]
            
            for vm_result in results['vms']:
                assert 'checks' in vm_result, f"VM {vm_result.get('vm_id')} missing checks"
                for check in required_checks:
                    assert check in vm_result['checks'], f"VM {vm_result.get('vm_id')} missing check {check}"
            
            self.logger.info(f"✓ Remote mode successfully checked {vm_count} VMs")
        
        finally:
            Path(inventory_file).unlink(missing_ok=True)
    
    def test_remote_mode_single_windows_vm(self):
        """Test remote mode with single Windows VM."""
        self.logger.info("Testing remote mode with Windows VM")
        
        # Find Windows VM in inventory
        windows_vms = [vm for vm in self.inventory.get('vms', []) if vm.get('os_type') == 'windows']
        
        if not windows_vms:
            self.logger.warning("No Windows VMs in inventory, skipping test")
            return
        
        # Create inventory with single Windows VM
        single_vm_inventory = {'vms': [windows_vms[0]]}
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(single_vm_inventory, f)
            inventory_file = f.name
        
        try:
            output_dir = self.output_dir / 'functional_remote_windows'
            output_dir.mkdir(exist_ok=True)
            
            result = self._run_command([
                '--mode', 'remote',
                '--inventory', inventory_file,
                '--output', str(output_dir),
                '--format', 'json'
            ])
            
            assert result.returncode == 0, f"Command failed with return code {result.returncode}"
            
            # Verify results
            json_files = list(output_dir.glob('results_*.json'))
            assert len(json_files) > 0, "No JSON output files generated"
            
            with open(json_files[0], 'r') as f:
                results = json.load(f)
            
            assert len(results['vms']) == 1, "Expected 1 VM result"
            vm_result = results['vms'][0]
            assert vm_result['os_type'] == 'windows', "VM should be Windows"
            assert 'hostname' in vm_result, "Missing hostname field"
            
            self.logger.info("✓ Windows VM check completed successfully")
        
        finally:
            Path(inventory_file).unlink(missing_ok=True)
    
    def test_remote_mode_single_linux_vm(self):
        """Test remote mode with single Linux VM."""
        self.logger.info("Testing remote mode with Linux VM")
        
        # Find Linux VM in inventory
        linux_vms = [vm for vm in self.inventory.get('vms', []) if vm.get('os_type') == 'linux']
        
        if not linux_vms:
            self.logger.warning("No Linux VMs in inventory, skipping test")
            return
        
        # Create inventory with single Linux VM
        single_vm_inventory = {'vms': [linux_vms[0]]}
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(single_vm_inventory, f)
            inventory_file = f.name
        
        try:
            output_dir = self.output_dir / 'functional_remote_linux'
            output_dir.mkdir(exist_ok=True)
            
            result = self._run_command([
                '--mode', 'remote',
                '--inventory', inventory_file,
                '--output', str(output_dir),
                '--format', 'json'
            ])
            
            assert result.returncode == 0, f"Command failed with return code {result.returncode}"
            
            # Verify results
            json_files = list(output_dir.glob('results_*.json'))
            assert len(json_files) > 0, "No JSON output files generated"
            
            with open(json_files[0], 'r') as f:
                results = json.load(f)
            
            assert len(results['vms']) == 1, "Expected 1 VM result"
            vm_result = results['vms'][0]
            assert vm_result['os_type'] == 'linux', "VM should be Linux"
            assert 'hostname' in vm_result, "Missing hostname field"
            
            self.logger.info("✓ Linux VM check completed successfully")
        
        finally:
            Path(inventory_file).unlink(missing_ok=True)
    
    def test_local_mode_execution(self):
        """Test local mode execution."""
        self.logger.info("Testing local mode execution")
        
        output_dir = self.output_dir / 'functional_local'
        output_dir.mkdir(exist_ok=True)
        
        result = self._run_command([
            '--mode', 'local',
            '--output', str(output_dir),
            '--format', 'json'
        ])
        
        assert result.returncode == 0, f"Command failed with return code {result.returncode}"
        
        # Verify output files exist
        json_files = list(output_dir.glob('local_result_*.json'))
        assert len(json_files) > 0, "No JSON output files generated"
        
        # Load and verify results
        with open(json_files[0], 'r') as f:
            results = json.load(f)
        
        assert 'vm_id' in results, "Missing vm_id field"
        assert 'hostname' in results, "Missing hostname field"
        assert 'checks' in results, "Missing checks field"
        
        # Verify all checks present
        required_checks = [
            'cpu_usage', 'memory_usage', 'storage_capacity',
            'ntp_configuration', 'antivirus', 'log_retention',
            'security_updates', 'password_policy', 'account_management',
            'domain_membership'
        ]
        
        for check in required_checks:
            assert check in results['checks'], f"Missing check {check}"
        
        self.logger.info("✓ Local mode execution completed successfully")
    
    def test_all_check_modules(self):
        """Test that all check modules execute successfully."""
        self.logger.info("Testing all check modules")
        
        # Use first VM from inventory
        if not self.inventory.get('vms'):
            self.logger.warning("No VMs in inventory, skipping test")
            return
        
        single_vm_inventory = {'vms': [self.inventory['vms'][0]]}
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(single_vm_inventory, f)
            inventory_file = f.name
        
        try:
            output_dir = self.output_dir / 'functional_all_checks'
            output_dir.mkdir(exist_ok=True)
            
            result = self._run_command([
                '--mode', 'remote',
                '--inventory', inventory_file,
                '--output', str(output_dir),
                '--format', 'json',
                '--verbose'
            ])
            
            assert result.returncode == 0, f"Command failed with return code {result.returncode}"
            
            # Load results
            json_files = list(output_dir.glob('results_*.json'))
            with open(json_files[0], 'r') as f:
                results = json.load(f)
            
            vm_result = results['vms'][0]
            checks = vm_result['checks']
            
            # Verify each check has required fields
            for check_name, check_result in checks.items():
                assert 'status' in check_result, f"Check {check_name} missing status"
                assert check_result['status'] in ['NORMAL', 'ABNORMAL', 'NOT_APPLICABLE'], \
                    f"Check {check_name} has invalid status: {check_result['status']}"
            
            self.logger.info(f"✓ All {len(checks)} check modules executed successfully")
        
        finally:
            Path(inventory_file).unlink(missing_ok=True)
