"""
Error handling system tests for VM Health Checker.

Tests error handling with unreachable VMs, authentication failures, and timeouts.
"""

import json
import logging
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, Any


class ErrorHandlingTests:
    """Error handling system tests."""
    
    def __init__(self, inventory: Dict[str, Any], output_dir: Path, verbose: bool = False):
        self.inventory = inventory
        self.output_dir = output_dir
        self.verbose = verbose
        self.logger = logging.getLogger(__name__)
        
        self.executable = self._find_executable()
    
    def _find_executable(self) -> str:
        """Find the vmhealthcheck executable."""
        candidates = [
            'vmhealthcheck.exe',
            'vmhealthcheck',
            'dist/vmhealthcheck.exe',
            'dist/vmhealthcheck',
            'python main.py'
        ]
        
        for candidate in candidates:
            if ' ' in candidate:
                return candidate
            elif Path(candidate).exists():
                return str(Path(candidate).absolute())
        
        return 'python main.py'
    
    def test_unreachable_vm_handling(self):
        """Test handling of unreachable VMs."""
        self.logger.info("Testing unreachable VM handling")
        
        # Create inventory with unreachable VM
        unreachable_vm = {
            'vm_id': 'unreachable_test',
            'display_name': 'Unreachable Test VM',
            'os_type': 'linux',
            'os_distro': 'ubuntu',
            'env_type': 'onprem',
            'host_or_ip': '192.0.2.1',  # TEST-NET-1 (unreachable)
            'port': 22,
            'auth_method': 'password',
            'username': 'testuser',
            'password_or_key': 'testpass',
            'ntp_policy_group': 'default',
            'av_product': 'ClamAV',
            'log_policy_group': 'default'
        }
        
        # Add a reachable VM if available
        test_inventory = {'vms': [unreachable_vm]}
        if self.inventory.get('vms'):
            test_inventory['vms'].append(self.inventory['vms'][0])
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(test_inventory, f)
            inventory_file = f.name
        
        try:
            output_dir = self.output_dir / 'error_unreachable'
            output_dir.mkdir(exist_ok=True)
            
            if self.executable.startswith('python'):
                cmd = self.executable.split() + [
                    '--mode', 'remote',
                    '--inventory', inventory_file,
                    '--output', str(output_dir),
                    '--format', 'json'
                ]
            else:
                cmd = [
                    self.executable,
                    '--mode', 'remote',
                    '--inventory', inventory_file,
                    '--output', str(output_dir),
                    '--format', 'json'
                ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=600
            )
            
            # Command should complete even with unreachable VM
            # Return code might be 0 or 1 depending on implementation
            assert result.returncode in [0, 1], f"Unexpected return code {result.returncode}"
            
            # Check that output was generated
            json_files = list(output_dir.glob('results_*.json'))
            
            if json_files:
                with open(json_files[0], 'r') as f:
                    results = json.load(f)
                
                # Find unreachable VM result
                unreachable_result = None
                for vm_result in results.get('vms', []):
                    if vm_result.get('vm_id') == 'unreachable_test':
                        unreachable_result = vm_result
                        break
                
                if unreachable_result:
                    # Checks should be marked as NOT_APPLICABLE or have error info
                    checks = unreachable_result.get('checks', {})
                    for check_name, check_result in checks.items():
                        status = check_result.get('status')
                        assert status in ['NOT_APPLICABLE', 'ABNORMAL'], \
                            f"Check {check_name} should be NOT_APPLICABLE or ABNORMAL for unreachable VM"
            
            self.logger.info("✓ Unreachable VM handled gracefully")
        
        finally:
            Path(inventory_file).unlink(missing_ok=True)
    
    def test_authentication_failure_handling(self):
        """Test handling of authentication failures."""
        self.logger.info("Testing authentication failure handling")
        
        if not self.inventory.get('vms'):
            self.logger.warning("No VMs in inventory, skipping test")
            return
        
        # Create VM with wrong credentials
        vm_with_bad_creds = self.inventory['vms'][0].copy()
        vm_with_bad_creds['vm_id'] = 'auth_fail_test'
        vm_with_bad_creds['password_or_key'] = 'wrong_password_12345'
        
        test_inventory = {'vms': [vm_with_bad_creds]}
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(test_inventory, f)
            inventory_file = f.name
        
        try:
            output_dir = self.output_dir / 'error_auth'
            output_dir.mkdir(exist_ok=True)
            
            if self.executable.startswith('python'):
                cmd = self.executable.split() + [
                    '--mode', 'remote',
                    '--inventory', inventory_file,
                    '--output', str(output_dir),
                    '--format', 'json'
                ]
            else:
                cmd = [
                    self.executable,
                    '--mode', 'remote',
                    '--inventory', inventory_file,
                    '--output', str(output_dir),
                    '--format', 'json'
                ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=600
            )
            
            # Command should complete even with auth failure
            assert result.returncode in [0, 1], f"Unexpected return code {result.returncode}"
            
            # Check that error was logged
            output = result.stdout + result.stderr
            assert 'auth' in output.lower() or 'password' in output.lower() or 'fail' in output.lower(), \
                "No authentication error message in output"
            
            self.logger.info("✓ Authentication failure handled gracefully")
        
        finally:
            Path(inventory_file).unlink(missing_ok=True)
    
    def test_mixed_success_and_failure(self):
        """Test that successful VMs are checked even when some fail."""
        self.logger.info("Testing mixed success and failure")
        
        if not self.inventory.get('vms'):
            self.logger.warning("No VMs in inventory, skipping test")
            return
        
        # Create inventory with both reachable and unreachable VMs
        unreachable_vm = {
            'vm_id': 'unreachable_mixed',
            'display_name': 'Unreachable VM',
            'os_type': 'linux',
            'os_distro': 'ubuntu',
            'env_type': 'onprem',
            'host_or_ip': '192.0.2.2',
            'port': 22,
            'auth_method': 'password',
            'username': 'testuser',
            'password_or_key': 'testpass',
            'ntp_policy_group': 'default',
            'av_product': 'ClamAV',
            'log_policy_group': 'default'
        }
        
        test_inventory = {
            'vms': [
                self.inventory['vms'][0],  # Reachable
                unreachable_vm,  # Unreachable
            ]
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(test_inventory, f)
            inventory_file = f.name
        
        try:
            output_dir = self.output_dir / 'error_mixed'
            output_dir.mkdir(exist_ok=True)
            
            if self.executable.startswith('python'):
                cmd = self.executable.split() + [
                    '--mode', 'remote',
                    '--inventory', inventory_file,
                    '--output', str(output_dir),
                    '--format', 'json'
                ]
            else:
                cmd = [
                    self.executable,
                    '--mode', 'remote',
                    '--inventory', inventory_file,
                    '--output', str(output_dir),
                    '--format', 'json'
                ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=600
            )
            
            # Command should complete
            assert result.returncode in [0, 1], f"Unexpected return code {result.returncode}"
            
            # Check that results were generated
            json_files = list(output_dir.glob('results_*.json'))
            
            if json_files:
                with open(json_files[0], 'r') as f:
                    results = json.load(f)
                
                # Should have results for both VMs
                assert len(results.get('vms', [])) == 2, "Expected results for 2 VMs"
                
                # Find reachable VM result
                reachable_result = None
                for vm_result in results['vms']:
                    if vm_result.get('vm_id') == self.inventory['vms'][0]['vm_id']:
                        reachable_result = vm_result
                        break
                
                if reachable_result:
                    # Reachable VM should have successful checks
                    checks = reachable_result.get('checks', {})
                    assert len(checks) > 0, "Reachable VM should have check results"
            
            self.logger.info("✓ Mixed success and failure handled correctly")
        
        finally:
            Path(inventory_file).unlink(missing_ok=True)
    
    def test_invalid_inventory_handling(self):
        """Test handling of invalid inventory file."""
        self.logger.info("Testing invalid inventory handling")
        
        # Create invalid inventory
        invalid_inventory = {
            'vms': [
                {
                    'vm_id': 'invalid_vm',
                    # Missing required fields
                }
            ]
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(invalid_inventory, f)
            inventory_file = f.name
        
        try:
            output_dir = self.output_dir / 'error_invalid'
            output_dir.mkdir(exist_ok=True)
            
            if self.executable.startswith('python'):
                cmd = self.executable.split() + [
                    '--mode', 'remote',
                    '--inventory', inventory_file,
                    '--output', str(output_dir),
                    '--format', 'json'
                ]
            else:
                cmd = [
                    self.executable,
                    '--mode', 'remote',
                    '--inventory', inventory_file,
                    '--output', str(output_dir),
                    '--format', 'json'
                ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=600
            )
            
            # Command should handle invalid inventory gracefully
            # May return error code or skip invalid entries
            
            # Check that error was logged
            output = result.stdout + result.stderr
            assert len(output) > 0, "No output generated"
            
            self.logger.info("✓ Invalid inventory handled gracefully")
        
        finally:
            Path(inventory_file).unlink(missing_ok=True)
    
    def test_error_logging(self):
        """Test that errors are properly logged."""
        self.logger.info("Testing error logging")
        
        # Create inventory with unreachable VM
        unreachable_vm = {
            'vm_id': 'error_log_test',
            'display_name': 'Error Log Test',
            'os_type': 'linux',
            'os_distro': 'ubuntu',
            'env_type': 'onprem',
            'host_or_ip': '192.0.2.3',
            'port': 22,
            'auth_method': 'password',
            'username': 'testuser',
            'password_or_key': 'testpass',
            'ntp_policy_group': 'default',
            'av_product': 'ClamAV',
            'log_policy_group': 'default'
        }
        
        test_inventory = {'vms': [unreachable_vm]}
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(test_inventory, f)
            inventory_file = f.name
        
        try:
            output_dir = self.output_dir / 'error_logging'
            output_dir.mkdir(exist_ok=True)
            
            if self.executable.startswith('python'):
                cmd = self.executable.split() + [
                    '--mode', 'remote',
                    '--inventory', inventory_file,
                    '--output', str(output_dir),
                    '--format', 'json',
                    '--verbose'
                ]
            else:
                cmd = [
                    self.executable,
                    '--mode', 'remote',
                    '--inventory', inventory_file,
                    '--output', str(output_dir),
                    '--format', 'json',
                    '--verbose'
                ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=600
            )
            
            # Check that errors are in output
            output = result.stdout + result.stderr
            
            # Should contain error-related keywords
            error_keywords = ['error', 'fail', 'unable', 'timeout', 'unreachable']
            has_error_message = any(keyword in output.lower() for keyword in error_keywords)
            
            assert has_error_message, "No error messages found in output"
            
            self.logger.info("✓ Errors properly logged")
        
        finally:
            Path(inventory_file).unlink(missing_ok=True)
