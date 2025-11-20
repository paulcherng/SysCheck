"""
Output format system tests for VM Health Checker.

Tests JSON, CSV, and Excel output formats with real VMs.
"""

import csv
import json
import logging
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, Any

try:
    import openpyxl
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False


class OutputFormatTests:
    """Output format system tests."""
    
    def __init__(self, inventory: Dict[str, Any], output_dir: Path, verbose: bool = False):
        self.inventory = inventory
        self.output_dir = output_dir
        self.verbose = verbose
        self.logger = logging.getLogger(__name__)
        
        # Path to vmhealthcheck executable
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
            timeout=600
        )
        
        if self.verbose:
            self.logger.debug(f"STDOUT: {result.stdout}")
            if result.stderr:
                self.logger.debug(f"STDERR: {result.stderr}")
        
        return result
    
    def test_json_output_format(self):
        """Test JSON output format generation and structure."""
        self.logger.info("Testing JSON output format")
        
        # Use first VM from inventory
        if not self.inventory.get('vms'):
            self.logger.warning("No VMs in inventory, skipping test")
            return
        
        single_vm_inventory = {'vms': [self.inventory['vms'][0]]}
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(single_vm_inventory, f)
            inventory_file = f.name
        
        try:
            output_dir = self.output_dir / 'format_json'
            output_dir.mkdir(exist_ok=True)
            
            result = self._run_command([
                '--mode', 'remote',
                '--inventory', inventory_file,
                '--output', str(output_dir),
                '--format', 'json'
            ])
            
            assert result.returncode == 0, f"Command failed with return code {result.returncode}"
            
            # Find and load JSON file
            json_files = list(output_dir.glob('results_*.json'))
            assert len(json_files) > 0, "No JSON output files generated"
            
            with open(json_files[0], 'r') as f:
                results = json.load(f)
            
            # Verify structure
            assert 'vms' in results, "Missing 'vms' key"
            assert 'summary' in results, "Missing 'summary' key"
            assert len(results['vms']) == 1, "Expected 1 VM result"
            
            vm_result = results['vms'][0]
            assert 'vm_id' in vm_result, "Missing vm_id"
            assert 'hostname' in vm_result, "Missing hostname"
            assert 'checks' in vm_result, "Missing checks"
            assert 'domain_membership' in vm_result['checks'], "Missing domain_membership check"
            
            self.logger.info("✓ JSON output format validated")
        
        finally:
            Path(inventory_file).unlink(missing_ok=True)
    
    def test_csv_output_format(self):
        """Test CSV output format generation and structure."""
        self.logger.info("Testing CSV output format")
        
        if not self.inventory.get('vms'):
            self.logger.warning("No VMs in inventory, skipping test")
            return
        
        single_vm_inventory = {'vms': [self.inventory['vms'][0]]}
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(single_vm_inventory, f)
            inventory_file = f.name
        
        try:
            output_dir = self.output_dir / 'format_csv'
            output_dir.mkdir(exist_ok=True)
            
            result = self._run_command([
                '--mode', 'remote',
                '--inventory', inventory_file,
                '--output', str(output_dir),
                '--format', 'csv'
            ])
            
            assert result.returncode == 0, f"Command failed with return code {result.returncode}"
            
            # Find and load CSV file
            csv_files = list(output_dir.glob('results_*.csv'))
            assert len(csv_files) > 0, "No CSV output files generated"
            
            with open(csv_files[0], 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                rows = list(reader)
            
            assert len(rows) > 0, "CSV file is empty"
            
            # Verify required columns
            required_columns = ['vm_id', 'hostname', 'os_type', 'domain_membership_status']
            for col in required_columns:
                assert col in rows[0], f"Missing column {col}"
            
            self.logger.info("✓ CSV output format validated")
        
        finally:
            Path(inventory_file).unlink(missing_ok=True)
    
    def test_excel_output_format(self):
        """Test Excel output format generation and structure."""
        if not OPENPYXL_AVAILABLE:
            self.logger.warning("openpyxl not available, skipping Excel test")
            return
        
        self.logger.info("Testing Excel output format")
        
        if not self.inventory.get('vms'):
            self.logger.warning("No VMs in inventory, skipping test")
            return
        
        single_vm_inventory = {'vms': [self.inventory['vms'][0]]}
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(single_vm_inventory, f)
            inventory_file = f.name
        
        try:
            output_dir = self.output_dir / 'format_excel'
            output_dir.mkdir(exist_ok=True)
            
            result = self._run_command([
                '--mode', 'remote',
                '--inventory', inventory_file,
                '--output', str(output_dir),
                '--format', 'excel'
            ])
            
            assert result.returncode == 0, f"Command failed with return code {result.returncode}"
            
            # Find and load Excel file
            excel_files = list(output_dir.glob('results_*.xlsx'))
            assert len(excel_files) > 0, "No Excel output files generated"
            
            wb = openpyxl.load_workbook(excel_files[0])
            
            # Verify sheets exist
            assert 'Summary' in wb.sheetnames, "Missing Summary sheet"
            assert 'Details' in wb.sheetnames, "Missing Details sheet"
            
            # Verify Details sheet has data
            details_sheet = wb['Details']
            assert details_sheet.max_row > 1, "Details sheet has no data rows"
            
            # Verify hostname column exists
            headers = [cell.value for cell in details_sheet[1]]
            assert 'hostname' in headers, "Missing hostname column"
            assert 'domain_membership_status' in headers, "Missing domain_membership_status column"
            
            self.logger.info("✓ Excel output format validated")
        
        finally:
            Path(inventory_file).unlink(missing_ok=True)
    
    def test_multiple_formats_simultaneously(self):
        """Test generating multiple output formats simultaneously."""
        self.logger.info("Testing multiple output formats")
        
        if not self.inventory.get('vms'):
            self.logger.warning("No VMs in inventory, skipping test")
            return
        
        single_vm_inventory = {'vms': [self.inventory['vms'][0]]}
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(single_vm_inventory, f)
            inventory_file = f.name
        
        try:
            output_dir = self.output_dir / 'format_multiple'
            output_dir.mkdir(exist_ok=True)
            
            result = self._run_command([
                '--mode', 'remote',
                '--inventory', inventory_file,
                '--output', str(output_dir),
                '--format', 'json', 'csv', 'excel'
            ])
            
            assert result.returncode == 0, f"Command failed with return code {result.returncode}"
            
            # Verify all formats generated
            json_files = list(output_dir.glob('results_*.json'))
            csv_files = list(output_dir.glob('results_*.csv'))
            excel_files = list(output_dir.glob('results_*.xlsx'))
            
            assert len(json_files) > 0, "No JSON files generated"
            assert len(csv_files) > 0, "No CSV files generated"
            
            if OPENPYXL_AVAILABLE:
                assert len(excel_files) > 0, "No Excel files generated"
            
            # Verify data consistency between formats
            with open(json_files[0], 'r') as f:
                json_data = json.load(f)
            
            with open(csv_files[0], 'r', encoding='utf-8') as f:
                csv_data = list(csv.DictReader(f))
            
            # Compare VM count
            assert len(json_data['vms']) == len(csv_data), "VM count mismatch between JSON and CSV"
            
            # Compare hostname
            json_hostname = json_data['vms'][0].get('hostname')
            csv_hostname = csv_data[0].get('hostname')
            assert json_hostname == csv_hostname, f"Hostname mismatch: JSON={json_hostname}, CSV={csv_hostname}"
            
            self.logger.info("✓ Multiple output formats validated")
        
        finally:
            Path(inventory_file).unlink(missing_ok=True)
    
    def test_hostname_in_all_formats(self):
        """Test that hostname is included in all output formats."""
        self.logger.info("Testing hostname in all formats")
        
        if not self.inventory.get('vms'):
            self.logger.warning("No VMs in inventory, skipping test")
            return
        
        single_vm_inventory = {'vms': [self.inventory['vms'][0]]}
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(single_vm_inventory, f)
            inventory_file = f.name
        
        try:
            output_dir = self.output_dir / 'format_hostname'
            output_dir.mkdir(exist_ok=True)
            
            result = self._run_command([
                '--mode', 'remote',
                '--inventory', inventory_file,
                '--output', str(output_dir),
                '--format', 'json', 'csv', 'excel'
            ])
            
            assert result.returncode == 0, f"Command failed"
            
            # Check JSON
            json_files = list(output_dir.glob('results_*.json'))
            with open(json_files[0], 'r') as f:
                json_data = json.load(f)
            assert 'hostname' in json_data['vms'][0], "Hostname missing from JSON"
            assert json_data['vms'][0]['hostname'] != '', "Hostname is empty in JSON"
            
            # Check CSV
            csv_files = list(output_dir.glob('results_*.csv'))
            with open(csv_files[0], 'r', encoding='utf-8') as f:
                csv_data = list(csv.DictReader(f))
            assert 'hostname' in csv_data[0], "Hostname missing from CSV"
            assert csv_data[0]['hostname'] != '', "Hostname is empty in CSV"
            
            # Check Excel
            if OPENPYXL_AVAILABLE:
                excel_files = list(output_dir.glob('results_*.xlsx'))
                wb = openpyxl.load_workbook(excel_files[0])
                details_sheet = wb['Details']
                headers = [cell.value for cell in details_sheet[1]]
                assert 'hostname' in headers, "Hostname column missing from Excel"
                
                # Check that hostname has value
                hostname_col = headers.index('hostname') + 1
                hostname_value = details_sheet.cell(row=2, column=hostname_col).value
                assert hostname_value is not None and hostname_value != '', "Hostname is empty in Excel"
            
            self.logger.info("✓ Hostname present in all formats")
        
        finally:
            Path(inventory_file).unlink(missing_ok=True)
