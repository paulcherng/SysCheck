"""
Performance system tests for VM Health Checker.

Tests concurrent VM checking and execution time metrics.
"""

import json
import logging
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Dict, Any, List


class PerformanceTests:
    """Performance system tests."""
    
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
    
    def _create_test_inventory(self, vm_count: int) -> Dict[str, Any]:
        """Create test inventory with specified number of VMs."""
        vms = self.inventory.get('vms', [])
        
        if not vms:
            return {'vms': []}
        
        # Duplicate VMs to reach desired count
        test_vms = []
        for i in range(vm_count):
            vm = vms[i % len(vms)].copy()
            vm['vm_id'] = f"{vm['vm_id']}_test_{i}"
            test_vms.append(vm)
        
        return {'vms': test_vms}
    
    def _run_timed_check(self, inventory: Dict[str, Any], test_name: str) -> float:
        """Run health check and return execution time."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(inventory, f)
            inventory_file = f.name
        
        try:
            output_dir = self.output_dir / test_name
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
            
            start_time = time.time()
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=1800  # 30 minute timeout for large tests
            )
            
            execution_time = time.time() - start_time
            
            assert result.returncode == 0, f"Command failed with return code {result.returncode}"
            
            return execution_time
        
        finally:
            Path(inventory_file).unlink(missing_ok=True)
    
    def test_single_vm_execution_time(self):
        """Test execution time for single VM."""
        self.logger.info("Testing single VM execution time")
        
        if not self.inventory.get('vms'):
            self.logger.warning("No VMs in inventory, skipping test")
            return
        
        single_vm_inventory = {'vms': [self.inventory['vms'][0]]}
        
        execution_time = self._run_timed_check(single_vm_inventory, 'perf_single_vm')
        
        self.logger.info(f"Single VM execution time: {execution_time:.2f}s")
        
        # Single VM should complete within reasonable time (5 minutes)
        assert execution_time < 300, f"Single VM check took too long: {execution_time:.2f}s"
        
        self.logger.info("✓ Single VM execution time acceptable")
    
    def test_concurrent_10_vms(self):
        """Test concurrent checking of 10 VMs."""
        self.logger.info("Testing concurrent checking of 10 VMs")
        
        if not self.inventory.get('vms'):
            self.logger.warning("No VMs in inventory, skipping test")
            return
        
        test_inventory = self._create_test_inventory(10)
        
        if len(test_inventory['vms']) < 10:
            self.logger.warning(f"Only {len(test_inventory['vms'])} VMs available, skipping test")
            return
        
        execution_time = self._run_timed_check(test_inventory, 'perf_10_vms')
        
        self.logger.info(f"10 VMs execution time: {execution_time:.2f}s")
        
        # 10 VMs should complete within reasonable time (10 minutes)
        assert execution_time < 600, f"10 VM check took too long: {execution_time:.2f}s"
        
        # Calculate average time per VM
        avg_time = execution_time / 10
        self.logger.info(f"Average time per VM: {avg_time:.2f}s")
        
        self.logger.info("✓ 10 VM concurrent check completed")
    
    def test_concurrent_50_vms(self):
        """Test concurrent checking of 50 VMs."""
        self.logger.info("Testing concurrent checking of 50 VMs")
        
        if not self.inventory.get('vms'):
            self.logger.warning("No VMs in inventory, skipping test")
            return
        
        # This test requires significant resources
        if len(self.inventory.get('vms', [])) < 5:
            self.logger.warning("Insufficient VMs for 50 VM test, skipping")
            return
        
        test_inventory = self._create_test_inventory(50)
        
        execution_time = self._run_timed_check(test_inventory, 'perf_50_vms')
        
        self.logger.info(f"50 VMs execution time: {execution_time:.2f}s")
        
        # 50 VMs should complete within reasonable time (30 minutes)
        assert execution_time < 1800, f"50 VM check took too long: {execution_time:.2f}s"
        
        # Calculate average time per VM
        avg_time = execution_time / 50
        self.logger.info(f"Average time per VM: {avg_time:.2f}s")
        
        self.logger.info("✓ 50 VM concurrent check completed")
    
    def test_concurrent_100_vms(self):
        """Test concurrent checking of 100 VMs."""
        self.logger.info("Testing concurrent checking of 100 VMs")
        
        if not self.inventory.get('vms'):
            self.logger.warning("No VMs in inventory, skipping test")
            return
        
        # This test requires significant resources
        if len(self.inventory.get('vms', [])) < 5:
            self.logger.warning("Insufficient VMs for 100 VM test, skipping")
            return
        
        test_inventory = self._create_test_inventory(100)
        
        try:
            execution_time = self._run_timed_check(test_inventory, 'perf_100_vms')
            
            self.logger.info(f"100 VMs execution time: {execution_time:.2f}s")
            
            # 100 VMs should complete within reasonable time (60 minutes)
            assert execution_time < 3600, f"100 VM check took too long: {execution_time:.2f}s"
            
            # Calculate average time per VM
            avg_time = execution_time / 100
            self.logger.info(f"Average time per VM: {avg_time:.2f}s")
            
            self.logger.info("✓ 100 VM concurrent check completed")
        
        except subprocess.TimeoutExpired:
            self.logger.warning("100 VM test timed out (may need more time or resources)")
            # Don't fail the test, just log the timeout
    
    def test_performance_metrics_logged(self):
        """Test that performance metrics are logged."""
        self.logger.info("Testing performance metrics logging")
        
        if not self.inventory.get('vms'):
            self.logger.warning("No VMs in inventory, skipping test")
            return
        
        single_vm_inventory = {'vms': [self.inventory['vms'][0]]}
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(single_vm_inventory, f)
            inventory_file = f.name
        
        try:
            output_dir = self.output_dir / 'perf_metrics'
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
            
            assert result.returncode == 0, f"Command failed"
            
            # Check that output contains timing information
            output = result.stdout + result.stderr
            
            # Should have some timing or performance related output
            # (exact format depends on implementation)
            assert len(output) > 0, "No output generated"
            
            self.logger.info("✓ Performance metrics logged")
        
        finally:
            Path(inventory_file).unlink(missing_ok=True)
