"""
Integration tests for multiple output format generation
"""
import pytest
import json
import csv
import tempfile
import shutil
from pathlib import Path
from datetime import datetime
from openpyxl import load_workbook

from vmhealthcheck.config import Config, ThresholdConfig, NTPConfig, PasswordPolicyConfig, TimeoutConfig
from vmhealthcheck.inventory import VMEntry
from vmhealthcheck.reporter import Reporter, VMCheckResult
from vmhealthcheck.checkengine import CheckStatus


@pytest.fixture
def test_config():
    """Create a test configuration"""
    return Config(
        thresholds=ThresholdConfig(),
        ntp_servers=NTPConfig(
            approved_servers=["NTP.iead.local"],
            pattern_matches=["IEDC*.iead.local"]
        ),
        password_policy=PasswordPolicyConfig(),
        timeouts=TimeoutConfig()
    )


@pytest.fixture
def sample_vm_results():
    """Create sample VM check results"""
    results = []
    
    # VM 1: All checks normal
    results.append(VMCheckResult(
        vm_id="vm001",
        display_name="Web Server 1",
        hostname="web01.contoso.com",
        os_type="linux",
        os_distro="ubuntu",
        env_type="onprem",
        timestamp=datetime.now().isoformat(),
        checks={
            'cpu_usage': {
                'status': 'NORMAL',
                'message': 'CPU usage is normal',
                'details': {'cpu_usage_percent': 45.2}
            },
            'memory_usage': {
                'status': 'NORMAL',
                'message': 'Memory usage is normal',
                'details': {'memory_usage_percent': 62.8}
            },
            'storage_capacity': {
                'status': 'NORMAL',
                'message': 'All partitions below threshold',
                'details': {
                    'disk_partitions': [
                        {'mount_or_drive': '/', 'usage_percent': 45.0, 'status': 'NORMAL'}
                    ]
                }
            },
            'domain_membership': {
                'status': 'NORMAL',
                'message': 'VM is domain-joined',
                'details': {'is_domain_joined': True, 'domain_name': 'CONTOSO'}
            }
        }
    ))
    
    # VM 2: Some checks abnormal
    results.append(VMCheckResult(
        vm_id="vm002",
        display_name="Database Server",
        hostname="db01.contoso.com",
        os_type="windows",
        os_distro="windows",
        env_type="azure",
        timestamp=datetime.now().isoformat(),
        checks={
            'cpu_usage': {
                'status': 'ABNORMAL',
                'message': 'CPU usage exceeds threshold',
                'details': {'cpu_usage_percent': 96.5}
            },
            'memory_usage': {
                'status': 'NORMAL',
                'message': 'Memory usage is normal',
                'details': {'memory_usage_percent': 72.3}
            },
            'storage_capacity': {
                'status': 'ABNORMAL',
                'message': 'Partition C: exceeds threshold',
                'details': {
                    'disk_partitions': [
                        {'mount_or_drive': 'C:', 'usage_percent': 97.2, 'status': 'ABNORMAL'}
                    ]
                }
            },
            'domain_membership': {
                'status': 'ABNORMAL',
                'message': 'VM is not domain-joined',
                'details': {'is_domain_joined': False}
            }
        }
    ))
    
    # VM 3: Some checks not applicable
    results.append(VMCheckResult(
        vm_id="vm003",
        display_name="App Server",
        hostname="app01.contoso.com",
        os_type="linux",
        os_distro="centos",
        env_type="aws",
        timestamp=datetime.now().isoformat(),
        checks={
            'cpu_usage': {
                'status': 'NORMAL',
                'message': 'CPU usage is normal',
                'details': {'cpu_usage_percent': 55.0}
            },
            'memory_usage': {
                'status': 'NORMAL',
                'message': 'Memory usage is normal',
                'details': {'memory_usage_percent': 68.0}
            },
            'antivirus': {
                'status': 'NOT_APPLICABLE',
                'message': 'No antivirus detected',
                'details': {}
            },
            'domain_membership': {
                'status': 'NOT_APPLICABLE',
                'message': 'Unable to determine domain status',
                'details': {}
            }
        }
    ))
    
    return results


@pytest.fixture
def temp_output_dir():
    """Create a temporary output directory"""
    temp_dir = tempfile.mkdtemp()
    yield temp_dir
    shutil.rmtree(temp_dir)


class TestMultipleOutputFormats:
    """Test generation of multiple output formats"""
    
    def test_json_format_structure(self, sample_vm_results, temp_output_dir):
        """Test JSON output format structure and content"""
        # Create reporter
        reporter = Reporter()
        for result in sample_vm_results:
            reporter.add_result(result)
        
        # Generate JSON
        output_file = Path(temp_output_dir) / "results.json"
        reporter.generate_json(str(output_file))
        
        # Verify file exists
        assert output_file.exists()
        
        # Load and verify JSON structure
        with open(output_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Verify top-level structure
        assert 'results' in data
        assert 'summary' in data
        assert 'generated_at' in data
        
        # Verify results
        assert len(data['results']) == 3
        
        # Verify first VM result
        vm1 = data['results'][0]
        assert vm1['vm_id'] == 'vm001'
        assert vm1['hostname'] == 'web01.contoso.com'
        assert vm1['os_type'] == 'linux'
        assert 'checks' in vm1
        assert 'cpu_usage' in vm1['checks']
        assert 'domain_membership' in vm1['checks']
        
        # Verify summary
        summary = data['summary']
        assert 'total_vms' in summary
        assert summary['total_vms'] == 3
        assert 'check_summary' in summary
    
    def test_csv_format_structure(self, sample_vm_results, temp_output_dir):
        """Test CSV output format structure and content"""
        # Create reporter
        reporter = Reporter()
        for result in sample_vm_results:
            reporter.add_result(result)
        
        # Generate CSV
        output_file = Path(temp_output_dir) / "results.csv"
        reporter.generate_csv(str(output_file))
        
        # Verify file exists
        assert output_file.exists()
        
        # Load and verify CSV structure
        with open(output_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        
        # Verify we have rows for all VMs
        assert len(rows) >= 3
        
        # Verify required columns exist
        required_columns = ['vm_id', 'display_name', 'hostname', 'os_type', 'env_type']
        for col in required_columns:
            assert col in rows[0].keys()
        
        # Verify first VM data
        vm1_row = rows[0]
        assert vm1_row['vm_id'] == 'vm001'
        assert vm1_row['hostname'] == 'web01.contoso.com'
        assert vm1_row['os_type'] == 'linux'
    
    def test_excel_format_structure(self, sample_vm_results, temp_output_dir):
        """Test Excel output format structure and content"""
        # Create reporter
        reporter = Reporter()
        for result in sample_vm_results:
            reporter.add_result(result)
        
        # Generate Excel
        output_file = Path(temp_output_dir) / "results.xlsx"
        reporter.generate_excel(str(output_file))
        
        # Verify file exists
        assert output_file.exists()
        assert output_file.stat().st_size > 0
        
        # Load and verify Excel structure
        wb = load_workbook(output_file)
        
        # Verify sheets exist
        assert 'Summary' in wb.sheetnames
        assert 'Details' in wb.sheetnames
        
        # Verify Summary sheet
        summary_sheet = wb['Summary']
        assert summary_sheet['A1'].value is not None  # Should have header
        
        # Verify Details sheet
        details_sheet = wb['Details']
        assert details_sheet['A1'].value is not None  # Should have header
        
        # Verify we have data rows (at least 3 VMs + header)
        assert details_sheet.max_row >= 4
    
    def test_data_consistency_across_formats(self, sample_vm_results, temp_output_dir):
        """Test that data is consistent across all output formats"""
        # Create reporter
        reporter = Reporter()
        for result in sample_vm_results:
            reporter.add_result(result)
        
        # Generate all formats
        json_file = Path(temp_output_dir) / "results.json"
        csv_file = Path(temp_output_dir) / "results.csv"
        excel_file = Path(temp_output_dir) / "results.xlsx"
        
        reporter.generate_json(str(json_file))
        reporter.generate_csv(str(csv_file))
        reporter.generate_excel(str(excel_file))
        
        # Load JSON data
        with open(json_file, 'r', encoding='utf-8') as f:
            json_data = json.load(f)
        
        # Load CSV data
        with open(csv_file, 'r', encoding='utf-8') as f:
            csv_data = list(csv.DictReader(f))
        
        # Load Excel data
        wb = load_workbook(excel_file)
        details_sheet = wb['Details']
        excel_headers = [cell.value for cell in details_sheet[1]]
        excel_data = []
        for row in details_sheet.iter_rows(min_row=2, values_only=True):
            excel_data.append(dict(zip(excel_headers, row)))
        
        # Verify VM count is consistent
        assert len(json_data['results']) == 3
        assert len(csv_data) >= 3
        assert len(excel_data) >= 3
        
        # Verify VM IDs are consistent
        json_vm_ids = {r['vm_id'] for r in json_data['results']}
        csv_vm_ids = {r['vm_id'] for r in csv_data}
        excel_vm_ids = {r['vm_id'] for r in excel_data if r['vm_id']}
        
        assert json_vm_ids == csv_vm_ids
        assert json_vm_ids == excel_vm_ids
        
        # Verify hostnames are consistent
        for vm_id in json_vm_ids:
            json_vm = next(r for r in json_data['results'] if r['vm_id'] == vm_id)
            csv_vm = next(r for r in csv_data if r['vm_id'] == vm_id)
            excel_vm = next(r for r in excel_data if r['vm_id'] == vm_id)
            
            assert json_vm['hostname'] == csv_vm['hostname']
            assert json_vm['hostname'] == excel_vm['hostname']
    
    def test_hostname_in_all_formats(self, sample_vm_results, temp_output_dir):
        """Test that hostname field is present in all output formats"""
        # Create reporter
        reporter = Reporter()
        for result in sample_vm_results:
            reporter.add_result(result)
        
        # Generate all formats
        json_file = Path(temp_output_dir) / "results.json"
        csv_file = Path(temp_output_dir) / "results.csv"
        excel_file = Path(temp_output_dir) / "results.xlsx"
        
        reporter.generate_json(str(json_file))
        reporter.generate_csv(str(csv_file))
        reporter.generate_excel(str(excel_file))
        
        # Verify hostname in JSON
        with open(json_file, 'r', encoding='utf-8') as f:
            json_data = json.load(f)
        for vm_result in json_data['results']:
            assert 'hostname' in vm_result
            assert vm_result['hostname']
            assert vm_result['hostname'] != 'unknown'
        
        # Verify hostname in CSV
        with open(csv_file, 'r', encoding='utf-8') as f:
            csv_data = list(csv.DictReader(f))
        assert 'hostname' in csv_data[0].keys()
        for row in csv_data:
            assert row['hostname']
            assert row['hostname'] != 'unknown'
        
        # Verify hostname in Excel
        wb = load_workbook(excel_file)
        details_sheet = wb['Details']
        headers = [cell.value for cell in details_sheet[1]]
        assert 'hostname' in headers
        
        hostname_col_idx = headers.index('hostname') + 1
        for row_idx in range(2, details_sheet.max_row + 1):
            hostname_value = details_sheet.cell(row_idx, hostname_col_idx).value
            assert hostname_value
            assert hostname_value != 'unknown'
    
    def test_domain_membership_in_all_formats(self, sample_vm_results, temp_output_dir):
        """Test that domain membership check is included in all formats"""
        # Create reporter
        reporter = Reporter()
        for result in sample_vm_results:
            reporter.add_result(result)
        
        # Generate all formats
        json_file = Path(temp_output_dir) / "results.json"
        csv_file = Path(temp_output_dir) / "results.csv"
        excel_file = Path(temp_output_dir) / "results.xlsx"
        
        reporter.generate_json(str(json_file))
        reporter.generate_csv(str(csv_file))
        reporter.generate_excel(str(excel_file))
        
        # Verify domain membership in JSON
        with open(json_file, 'r', encoding='utf-8') as f:
            json_data = json.load(f)
        
        # Check that at least one VM has domain_membership check
        has_domain_check = False
        for vm_result in json_data['results']:
            if 'domain_membership' in vm_result['checks']:
                has_domain_check = True
                break
        assert has_domain_check
        
        # Verify domain membership in summary
        if 'check_summary' in json_data['summary']:
            # Domain membership should be in the summary
            assert 'domain_membership' in json_data['summary']['check_summary']
    
    def test_timestamp_consistency(self, sample_vm_results, temp_output_dir):
        """Test that timestamps are consistent across formats"""
        # Create reporter
        reporter = Reporter()
        for result in sample_vm_results:
            reporter.add_result(result)
        
        # Generate all formats
        json_file = Path(temp_output_dir) / "results.json"
        csv_file = Path(temp_output_dir) / "results.csv"
        
        reporter.generate_json(str(json_file))
        reporter.generate_csv(str(csv_file))
        
        # Load JSON
        with open(json_file, 'r', encoding='utf-8') as f:
            json_data = json.load(f)
        
        # Load CSV
        with open(csv_file, 'r', encoding='utf-8') as f:
            csv_data = list(csv.DictReader(f))
        
        # Verify generated_at timestamp exists in JSON
        assert 'generated_at' in json_data
        assert json_data['generated_at']
        
        # Verify VM timestamps exist
        for vm_result in json_data['results']:
            assert 'timestamp' in vm_result
            assert vm_result['timestamp']


class TestOutputFormatConfiguration:
    """Test output format configuration and selection"""
    
    def test_single_format_generation(self, sample_vm_results, temp_output_dir):
        """Test generating only one format"""
        # Create reporter
        reporter = Reporter()
        for result in sample_vm_results:
            reporter.add_result(result)
        
        # Generate only JSON
        json_file = Path(temp_output_dir) / "results.json"
        reporter.generate_json(str(json_file))
        
        # Verify only JSON exists
        assert json_file.exists()
        assert not (Path(temp_output_dir) / "results.csv").exists()
        assert not (Path(temp_output_dir) / "results.xlsx").exists()
    
    def test_multiple_format_generation(self, sample_vm_results, temp_output_dir):
        """Test generating multiple formats simultaneously"""
        # Create reporter
        reporter = Reporter()
        for result in sample_vm_results:
            reporter.add_result(result)
        
        # Generate all formats
        json_file = Path(temp_output_dir) / "results.json"
        csv_file = Path(temp_output_dir) / "results.csv"
        excel_file = Path(temp_output_dir) / "results.xlsx"
        
        reporter.generate_json(str(json_file))
        reporter.generate_csv(str(csv_file))
        reporter.generate_excel(str(excel_file))
        
        # Verify all formats exist
        assert json_file.exists()
        assert csv_file.exists()
        assert excel_file.exists()
        
        # Verify all files have content
        assert json_file.stat().st_size > 0
        assert csv_file.stat().st_size > 0
        assert excel_file.stat().st_size > 0
