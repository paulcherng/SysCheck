"""
Integration tests using Docker containers for VM simulation
"""
import pytest
import json
import tempfile
import shutil
from pathlib import Path
from datetime import datetime

from vmhealthcheck.config import Config, ThresholdConfig, NTPConfig, PasswordPolicyConfig, TimeoutConfig
from vmhealthcheck.inventory import VMEntry
from vmhealthcheck.connection.ssh_adapter import SSHAdapter
from vmhealthcheck.osprobe.linux_probe import LinuxProbe
from vmhealthcheck.checkengine import CheckEngine, CheckStatus
from vmhealthcheck.checks.cpu_check import CPUCheck
from vmhealthcheck.checks.memory_check import MemoryCheck
from vmhealthcheck.checks.disk_check import DiskCheck
from vmhealthcheck.reporter import Reporter, VMCheckResult


# Mark tests that require Docker
pytestmark = pytest.mark.docker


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
def ubuntu_vm_entry():
    """Create a VM entry for Ubuntu Docker container"""
    return VMEntry(
        vm_id="ubuntu_test",
        display_name="Ubuntu Test Container",
        os_type="linux",
        os_distro="ubuntu",
        env_type="onprem",
        host_or_ip="localhost",
        port=2222,  # Docker container SSH port
        auth_method="password",
        username="testuser",
        password_or_key="testpass",
        ntp_policy_group="default",
        av_product="",
        log_policy_group="default",
        sudo_password="testpass"
    )


@pytest.mark.skipif(
    "not config.getoption('--docker')",
    reason="Requires Docker containers (use --docker flag)"
)
class TestDockerContainerIntegration:
    """Test integration with Docker containers simulating VMs"""
    
    def test_ssh_connection_to_ubuntu_container(self, test_config, ubuntu_vm_entry):
        """Test SSH connection to Ubuntu Docker container"""
        # Create SSH adapter
        connection = SSHAdapter(timeout=30)
        
        try:
            # Connect to container
            connection.connect(ubuntu_vm_entry)
            
            # Execute simple command
            result = connection.execute_command("echo 'test'")
            
            # Verify connection works
            assert result.exit_code == 0
            assert 'test' in result.stdout
            
        finally:
            connection.disconnect()
    
    def test_end_to_end_checks_on_ubuntu_container(self, test_config, ubuntu_vm_entry):
        """Test complete check execution on Ubuntu Docker container"""
        # Create SSH connection
        connection = SSHAdapter(timeout=30)
        
        try:
            # Connect
            connection.connect(ubuntu_vm_entry)
            
            # Create OS probe
            os_probe = LinuxProbe(connection)
            os_probe.set_sudo_password(ubuntu_vm_entry.sudo_password)
            
            # Create check engine
            engine = CheckEngine(test_config, connection, os_probe, vm=ubuntu_vm_entry)
            
            # Register checks
            engine.register_check(CPUCheck())
            engine.register_check(MemoryCheck())
            engine.register_check(DiskCheck())
            
            # Run checks
            results = engine.run_all_checks()
            
            # Verify results
            assert len(results) >= 3
            assert 'cpu_usage' in results
            assert 'memory_usage' in results
            assert 'storage_capacity' in results
            
            # Verify each check has valid status
            for check_name, result in results.items():
                assert result.status in [CheckStatus.NORMAL, CheckStatus.ABNORMAL, CheckStatus.NOT_APPLICABLE]
                assert isinstance(result.details, dict)
            
        finally:
            connection.disconnect()
    
    def test_hostname_retrieval_from_container(self, test_config, ubuntu_vm_entry):
        """Test hostname retrieval from Docker container"""
        # Create SSH connection
        connection = SSHAdapter(timeout=30)
        
        try:
            # Connect
            connection.connect(ubuntu_vm_entry)
            
            # Create OS probe
            os_probe = LinuxProbe(connection)
            
            # Get hostname
            hostname = os_probe.get_hostname()
            
            # Verify hostname
            assert hostname
            assert isinstance(hostname, str)
            assert len(hostname) > 0
            assert hostname != "unknown"
            
        finally:
            connection.disconnect()


@pytest.mark.skipif(
    "not config.getoption('--docker')",
    reason="Requires Docker containers (use --docker flag)"
)
class TestSudoPasswordAuthentication:
    """Test sudo password authentication on Linux VMs"""
    
    def test_sudo_command_execution_with_password(self, test_config, ubuntu_vm_entry):
        """Test executing sudo commands with password"""
        # Create SSH connection
        connection = SSHAdapter(timeout=30)
        
        try:
            # Connect
            connection.connect(ubuntu_vm_entry)
            
            # Create OS probe with sudo password
            os_probe = LinuxProbe(connection)
            os_probe.set_sudo_password(ubuntu_vm_entry.sudo_password)
            
            # Execute a command that requires sudo
            result = connection.execute_command("sudo whoami")
            
            # Verify sudo worked (should return 'root')
            assert result.exit_code == 0
            assert 'root' in result.stdout.lower()
            
        finally:
            connection.disconnect()
    
    def test_sudo_password_not_logged(self, test_config, ubuntu_vm_entry, caplog):
        """Test that sudo password is not logged"""
        import logging
        caplog.set_level(logging.DEBUG)
        
        # Create SSH connection
        connection = SSHAdapter(timeout=30)
        
        try:
            # Connect
            connection.connect(ubuntu_vm_entry)
            
            # Create OS probe with sudo password
            os_probe = LinuxProbe(connection)
            os_probe.set_sudo_password(ubuntu_vm_entry.sudo_password)
            
            # Execute sudo command
            connection.execute_command("sudo whoami")
            
            # Verify password not in logs
            for record in caplog.records:
                assert ubuntu_vm_entry.sudo_password not in record.message
                assert ubuntu_vm_entry.sudo_password not in str(record.args)
            
        finally:
            connection.disconnect()


def pytest_addoption(parser):
    """Add custom command line options"""
    parser.addoption(
        "--docker",
        action="store_true",
        default=False,
        help="Run tests that require Docker containers"
    )


def pytest_configure(config):
    """Configure pytest with custom markers"""
    config.addinivalue_line(
        "markers", "docker: mark test as requiring Docker containers"
    )
