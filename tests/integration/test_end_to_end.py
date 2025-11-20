"""
Integration tests for end-to-end check execution
"""
import pytest
import json
import csv
import tempfile
import shutil
from pathlib import Path
from datetime import datetime
from unittest.mock import Mock, patch

from vmhealthcheck.config import Config, ThresholdConfig, NTPConfig, PasswordPolicyConfig, TimeoutConfig
from vmhealthcheck.inventory import VMEntry
from vmhealthcheck.connection.local_adapter import LocalAdapter
from vmhealthcheck.osprobe.linux_probe import LinuxProbe
from vmhealthcheck.osprobe.windows_probe import WindowsProbe
from vmhealthcheck.checkengine import CheckEngine, CheckStatus
from vmhealthcheck.checks.cpu_check import CPUCheck
from vmhealthcheck.checks.memory_check import MemoryCheck
from vmhealthcheck.checks.disk_check import DiskCheck
from vmhealthcheck.checks.ntp_check import NTPCheck
from vmhealthcheck.reporter import Reporter, VMCheckResult
import platform


@pytest.fixture
def test_config():
    """Create a test configuration"""
    return Config(
        thresholds=ThresholdConfig(
            cpu_usage_percent=95.0,
            memory_usage_percent=95.0,
            disk_usage_percent=95.0,
            av_definition_age_days=3,
            av_scan_age_days=30,
            security_update_age_days=60,
            log_retention_days=180
        ),
        ntp_servers=NTPConfig(
            approved_servers=["NTP.iead.local", "watch.stdtime.gov.tw"],
            pattern_matches=["IEDC*.iead.local"]
        ),
        password_policy=PasswordPolicyConfig(
            privileged_min_length=12,
            high_privilege_min_length=8,
            max_password_age_days=90,
            complexity_classes_required=3
        ),
        timeouts=TimeoutConfig(
            connection_timeout=30,
            command_timeout=60,
            vm_check_timeout=600
        )
    )


@pytest.fixture
def test_vm_entry():
    """Create a test VM entry"""
    return VMEntry(
        vm_id="test_vm_001",
        display_name="Test VM",
        os_type="linux" if platform.system().lower() != "windows" else "windows",
        os_distro=platform.system().lower(),
        env_type="onprem",
        host_or_ip="localhost",
        port=22,
        auth_method="local",
        username="testuser",
        password_or_key="",
        ntp_policy_group="default",
        av_product="",
        log_policy_group="default",
        sudo_password=""
    )


@pytest.fixture
def temp_output_dir():
    """Create a temporary output directory"""
    temp_dir = tempfile.mkdtemp()
    yield temp_dir
    shutil.rmtree(temp_dir)


class TestEndToEndExecution:
    """Test end-to-end check execution"""
    
    def test_local_mode_execution(self, test_config, test_vm_entry):
        """Test complete local mode execution"""
        # Create local connection
        connection = LocalAdapter(timeout=30)
        connection.connect()
        
        # Create OS probe based on platform
        if platform.system().lower() == "windows":
            os_probe = WindowsProbe(connection)
        else:
            os_probe = LinuxProbe(connection)
        
        # Create check engine
        engine = CheckEngine(test_config, connection, os_probe, vm=test_vm_entry)
        
        # Register basic checks
        engine.register_check(CPUCheck())
        engine.register_check(MemoryCheck())
        engine.register_check(DiskCheck())
        
        # Run all checks
        results = engine.run_all_checks()
        
        # Verify results
        assert len(results) == 3
        assert 'cpu_usage' in results
        assert 'memory_usage' in results
        assert 'storage_capacity' in results
        
        # Verify each result has required fields
        for check_name, result in results.items():
            assert result.check_name == check_name
            assert result.status in [CheckStatus.NORMAL, CheckStatus.ABNORMAL, CheckStatus.NOT_APPLICABLE]
            assert isinstance(result.details, dict)
            assert isinstance(result.message, str)
        
        # Cleanup
        connection.disconnect()
    
    def test_hostname_retrieval(self, test_config, test_vm_entry):
        """Test hostname retrieval from local machine"""
        # Create local connection
        connection = LocalAdapter(timeout=30)
        connection.connect()
        
        # Create OS probe
        if platform.system().lower() == "windows":
            os_probe = WindowsProbe(connection)
        else:
            os_probe = LinuxProbe(connection)
        
        # Get hostname
        hostname = os_probe.get_hostname()
        
        # Verify hostname is not empty
        assert hostname
        assert isinstance(hostname, str)
        assert len(hostname) > 0
        assert hostname != "unknown"
        
        # Cleanup
        connection.disconnect()
    
    def test_check_engine_error_handling(self, test_config, test_vm_entry):
        """Test that check engine handles individual check failures gracefully"""
        # Create local connection
        connection = LocalAdapter(timeout=30)
        connection.connect()
        
        # Create OS probe
        if platform.system().lower() == "windows":
            os_probe = WindowsProbe(connection)
        else:
            os_probe = LinuxProbe(connection)
        
        # Create check engine
        engine = CheckEngine(test_config, connection, os_probe, vm=test_vm_entry)
        
        # Register checks including one that might fail
        engine.register_check(CPUCheck())
        engine.register_check(MemoryCheck())
        engine.register_check(NTPCheck())  # This might fail if NTP not configured
        
        # Run all checks - should not raise exception
        results = engine.run_all_checks()
        
        # Verify we got results for all checks
        assert len(results) >= 2  # At least CPU and memory should work
        
        # Verify that failed checks are marked appropriately
        for check_name, result in results.items():
            assert result.status in [CheckStatus.NORMAL, CheckStatus.ABNORMAL, CheckStatus.NOT_APPLICABLE]
        
        # Cleanup
        connection.disconnect()


class TestReportGeneration:
    """Test report generation with real check results"""
    
    def test_json_report_generation(self, test_config, test_vm_entry, temp_output_dir):
        """Test JSON report generation"""
        # Create reporter
        reporter = Reporter()
        
        # Create sample check results
        check_results = {
            'cpu_usage': {
                'status': 'NORMAL',
                'message': 'CPU usage is normal',
                'details': {'cpu_usage_percent': 45.2}
            },
            'memory_usage': {
                'status': 'NORMAL',
                'message': 'Memory usage is normal',
                'details': {'memory_usage_percent': 62.8}
            }
        }
        
        # Add result
        vm_result = VMCheckResult(
            vm_id=test_vm_entry.vm_id,
            display_name=test_vm_entry.display_name,
            hostname="test-hostname",
            os_type=test_vm_entry.os_type,
            os_distro=test_vm_entry.os_distro,
            env_type=test_vm_entry.env_type,
            timestamp=datetime.now().isoformat(),
            checks=check_results
        )
        reporter.add_result(vm_result)
        
        # Generate JSON report
        output_file = Path(temp_output_dir) / "test_results.json"
        reporter.generate_json(str(output_file))
        
        # Verify file exists
        assert output_file.exists()
        
        # Verify JSON content
        with open(output_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        assert 'results' in data
        assert 'summary' in data
        assert len(data['results']) == 1
        assert data['results'][0]['vm_id'] == test_vm_entry.vm_id
        assert data['results'][0]['hostname'] == "test-hostname"
    
    def test_csv_report_generation(self, test_config, test_vm_entry, temp_output_dir):
        """Test CSV report generation"""
        # Create reporter
        reporter = Reporter()
        
        # Create sample check results
        check_results = {
            'cpu_usage': {
                'status': 'NORMAL',
                'message': 'CPU usage is normal',
                'details': {'cpu_usage_percent': 45.2}
            }
        }
        
        # Add result
        vm_result = VMCheckResult(
            vm_id=test_vm_entry.vm_id,
            display_name=test_vm_entry.display_name,
            hostname="test-hostname",
            os_type=test_vm_entry.os_type,
            os_distro=test_vm_entry.os_distro,
            env_type=test_vm_entry.env_type,
            timestamp=datetime.now().isoformat(),
            checks=check_results
        )
        reporter.add_result(vm_result)
        
        # Generate CSV report
        output_file = Path(temp_output_dir) / "test_results.csv"
        reporter.generate_csv(str(output_file))
        
        # Verify file exists
        assert output_file.exists()
        
        # Verify CSV content
        with open(output_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        
        assert len(rows) >= 1
        assert rows[0]['vm_id'] == test_vm_entry.vm_id
        assert rows[0]['hostname'] == "test-hostname"
    
    def test_excel_report_generation(self, test_config, test_vm_entry, temp_output_dir):
        """Test Excel report generation"""
        # Create reporter
        reporter = Reporter()
        
        # Create sample check results
        check_results = {
            'cpu_usage': {
                'status': 'NORMAL',
                'message': 'CPU usage is normal',
                'details': {'cpu_usage_percent': 45.2}
            }
        }
        
        # Add result
        vm_result = VMCheckResult(
            vm_id=test_vm_entry.vm_id,
            display_name=test_vm_entry.display_name,
            hostname="test-hostname",
            os_type=test_vm_entry.os_type,
            os_distro=test_vm_entry.os_distro,
            env_type=test_vm_entry.env_type,
            timestamp=datetime.now().isoformat(),
            checks=check_results
        )
        reporter.add_result(vm_result)
        
        # Generate Excel report
        output_file = Path(temp_output_dir) / "test_results.xlsx"
        reporter.generate_excel(str(output_file))
        
        # Verify file exists
        assert output_file.exists()
        
        # Verify file is not empty
        assert output_file.stat().st_size > 0
    
    def test_multiple_format_generation(self, test_config, test_vm_entry, temp_output_dir):
        """Test generating multiple output formats simultaneously"""
        # Create reporter
        reporter = Reporter()
        
        # Create sample check results
        check_results = {
            'cpu_usage': {
                'status': 'NORMAL',
                'message': 'CPU usage is normal',
                'details': {'cpu_usage_percent': 45.2}
            }
        }
        
        # Add result
        vm_result = VMCheckResult(
            vm_id=test_vm_entry.vm_id,
            display_name=test_vm_entry.display_name,
            hostname="test-hostname",
            os_type=test_vm_entry.os_type,
            os_distro=test_vm_entry.os_distro,
            env_type=test_vm_entry.env_type,
            timestamp=datetime.now().isoformat(),
            checks=check_results
        )
        reporter.add_result(vm_result)
        
        # Generate all formats
        json_file = Path(temp_output_dir) / "test_results.json"
        csv_file = Path(temp_output_dir) / "test_results.csv"
        excel_file = Path(temp_output_dir) / "test_results.xlsx"
        
        reporter.generate_json(str(json_file))
        reporter.generate_csv(str(csv_file))
        reporter.generate_excel(str(excel_file))
        
        # Verify all files exist
        assert json_file.exists()
        assert csv_file.exists()
        assert excel_file.exists()
        
        # Verify data consistency across formats
        with open(json_file, 'r', encoding='utf-8') as f:
            json_data = json.load(f)
        
        with open(csv_file, 'r', encoding='utf-8') as f:
            csv_data = list(csv.DictReader(f))
        
        # Check that VM ID is consistent
        assert json_data['results'][0]['vm_id'] == csv_data[0]['vm_id']
        assert json_data['results'][0]['hostname'] == csv_data[0]['hostname']


class TestLocalModeIntegration:
    """Test local mode integration"""
    
    def test_local_mode_with_real_checks(self, test_config):
        """Test local mode with real system checks"""
        # Detect local OS
        os_type = 'windows' if platform.system().lower() == 'windows' else 'linux'
        
        # Create local VM entry
        local_vm = VMEntry(
            vm_id='local',
            display_name=platform.node(),
            os_type=os_type,
            os_distro=platform.system().lower(),
            env_type='onprem',
            host_or_ip='localhost',
            port=0,
            auth_method='local',
            username='',
            password_or_key='',
            ntp_policy_group='default',
            av_product='',
            log_policy_group='default',
            sudo_password=''
        )
        
        # Create local connection
        connection = LocalAdapter(timeout=30)
        connection.connect()
        
        # Create OS probe
        if os_type == 'windows':
            os_probe = WindowsProbe(connection)
        else:
            os_probe = LinuxProbe(connection)
        
        # Create check engine
        engine = CheckEngine(test_config, connection, os_probe, vm=local_vm)
        
        # Register all basic checks
        engine.register_check(CPUCheck())
        engine.register_check(MemoryCheck())
        engine.register_check(DiskCheck())
        
        # Run checks
        results = engine.run_all_checks()
        
        # Verify results
        assert len(results) >= 3
        
        # Verify CPU check
        cpu_result = results.get('cpu_usage')
        assert cpu_result is not None
        assert cpu_result.status in [CheckStatus.NORMAL, CheckStatus.ABNORMAL]
        assert 'cpu_usage_percent' in cpu_result.details
        
        # Verify memory check
        memory_result = results.get('memory_usage')
        assert memory_result is not None
        assert memory_result.status in [CheckStatus.NORMAL, CheckStatus.ABNORMAL]
        assert 'memory_usage_percent' in memory_result.details
        
        # Verify disk check
        disk_result = results.get('storage_capacity')
        assert disk_result is not None
        assert disk_result.status in [CheckStatus.NORMAL, CheckStatus.ABNORMAL]
        assert 'disk_partitions' in disk_result.details
        
        # Cleanup
        connection.disconnect()
    
    def test_local_mode_hostname_in_report(self, test_config, temp_output_dir):
        """Test that hostname is included in local mode report"""
        # Detect local OS
        os_type = 'windows' if platform.system().lower() == 'windows' else 'linux'
        
        # Create local VM entry
        local_vm = VMEntry(
            vm_id='local',
            display_name=platform.node(),
            os_type=os_type,
            os_distro=platform.system().lower(),
            env_type='onprem',
            host_or_ip='localhost',
            port=0,
            auth_method='local',
            username='',
            password_or_key='',
            ntp_policy_group='default',
            av_product='',
            log_policy_group='default',
            sudo_password=''
        )
        
        # Create local connection
        connection = LocalAdapter(timeout=30)
        connection.connect()
        
        # Create OS probe
        if os_type == 'windows':
            os_probe = WindowsProbe(connection)
        else:
            os_probe = LinuxProbe(connection)
        
        # Get hostname
        hostname = os_probe.get_hostname()
        
        # Create check results
        check_results = {
            'cpu_usage': {
                'status': 'NORMAL',
                'message': 'CPU usage is normal',
                'details': {'cpu_usage_percent': 45.2}
            }
        }
        
        # Create VM result with hostname
        vm_result = VMCheckResult(
            vm_id=local_vm.vm_id,
            display_name=local_vm.display_name,
            hostname=hostname,
            os_type=local_vm.os_type,
            os_distro=local_vm.os_distro,
            env_type=local_vm.env_type,
            timestamp=datetime.now().isoformat(),
            checks=check_results
        )
        
        # Create reporter and generate report
        reporter = Reporter()
        reporter.add_result(vm_result)
        
        output_file = Path(temp_output_dir) / "local_results.json"
        reporter.generate_json(str(output_file))
        
        # Verify hostname in report
        with open(output_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        assert data['results'][0]['hostname'] == hostname
        assert data['results'][0]['hostname'] != "unknown"
        
        # Cleanup
        connection.disconnect()
