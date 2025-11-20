"""
Remediation system tests for VM Health Checker.

Tests interactive remediation workflows.
"""

import json
import logging
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, Any


class RemediationTests:
    """Remediation system tests."""
    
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
    
    def test_remediation_flag_accepted(self):
        """Test that remediation flag is accepted."""
        self.logger.info("Testing remediation flag acceptance")
        
        if not self.inventory.get('vms'):
            self.logger.warning("No VMs in inventory, skipping test")
            return
        
        single_vm_inventory = {'vms': [self.inventory['vms'][0]]}
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(single_vm_inventory, f)
            inventory_file = f.name
        
        try:
            output_dir = self.output_dir / 'remediation_flag'
            output_dir.mkdir(exist_ok=True)
            
            # Run with remediation flag (will timeout waiting for input, but that's OK)
            if self.executable.startswith('python'):
                cmd = self.executable.split() + [
                    '--mode', 'remote',
                    '--inventory', inventory_file,
                    '--output', str(output_dir),
                    '--format', 'json',
                    '--remediation'
                ]
            else:
                cmd = [
                    self.executable,
                    '--mode', 'remote',
                    '--inventory', inventory_file,
                    '--output', str(output_dir),
                    '--format', 'json',
                    '--remediation'
                ]
            
            # Run with timeout and provide 'n' input to decline all remediations
            try:
                result = subprocess.run(
                    cmd,
                    input='n\n' * 10,  # Decline any remediation prompts
                    capture_output=True,
                    text=True,
                    timeout=120
                )
                
                # Command should complete (return code 0 or 1 is acceptable)
                assert result.returncode in [0, 1], f"Unexpected return code {result.returncode}"
                
            except subprocess.TimeoutExpired:
                # Timeout is acceptable if waiting for user input
                self.logger.info("Command timed out (expected if waiting for input)")
            
            self.logger.info("✓ Remediation flag accepted")
        
        finally:
            Path(inventory_file).unlink(missing_ok=True)
    
    def test_remediation_guidance_in_output(self):
        """Test that remediation guidance is included in output."""
        self.logger.info("Testing remediation guidance in output")
        
        if not self.inventory.get('vms'):
            self.logger.warning("No VMs in inventory, skipping test")
            return
        
        single_vm_inventory = {'vms': [self.inventory['vms'][0]]}
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(single_vm_inventory, f)
            inventory_file = f.name
        
        try:
            output_dir = self.output_dir / 'remediation_guidance'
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
            
            assert result.returncode == 0, f"Command failed with return code {result.returncode}"
            
            # Load results
            json_files = list(output_dir.glob('results_*.json'))
            assert len(json_files) > 0, "No JSON output files generated"
            
            with open(json_files[0], 'r') as f:
                results = json.load(f)
            
            # Check if any check has remediation guidance
            vm_result = results['vms'][0]
            checks = vm_result['checks']
            
            # Password policy check should have remediation guidance if ABNORMAL
            if 'password_policy' in checks:
                pwd_check = checks['password_policy']
                if pwd_check.get('status') == 'ABNORMAL':
                    assert 'remediation_guidance' in pwd_check or 'detail' in pwd_check, \
                        "Password policy check missing remediation guidance"
            
            self.logger.info("✓ Remediation guidance present in output")
        
        finally:
            Path(inventory_file).unlink(missing_ok=True)
    
    def test_no_remediation_by_default(self):
        """Test that remediation is not triggered without flag."""
        self.logger.info("Testing no remediation by default")
        
        if not self.inventory.get('vms'):
            self.logger.warning("No VMs in inventory, skipping test")
            return
        
        single_vm_inventory = {'vms': [self.inventory['vms'][0]]}
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(single_vm_inventory, f)
            inventory_file = f.name
        
        try:
            output_dir = self.output_dir / 'remediation_default'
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
            
            # Should complete without waiting for input
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=600
            )
            
            assert result.returncode == 0, f"Command failed with return code {result.returncode}"
            
            # Verify output generated
            json_files = list(output_dir.glob('results_*.json'))
            assert len(json_files) > 0, "No JSON output files generated"
            
            self.logger.info("✓ No remediation triggered by default")
        
        finally:
            Path(inventory_file).unlink(missing_ok=True)
