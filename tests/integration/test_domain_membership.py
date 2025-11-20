"""
Integration tests for domain membership detection
"""
import pytest
import platform
from unittest.mock import Mock, patch

from vmhealthcheck.config import Config, ThresholdConfig, NTPConfig, PasswordPolicyConfig, TimeoutConfig
from vmhealthcheck.inventory import VMEntry
from vmhealthcheck.connection.local_adapter import LocalAdapter
from vmhealthcheck.connection.base import CommandResult
from vmhealthcheck.osprobe.linux_probe import LinuxProbe
from vmhealthcheck.osprobe.windows_probe import WindowsProbe
from vmhealthcheck.checks.domain_join_check import DomainJoinCheck
from vmhealthcheck.checks.base import CheckContext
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
def test_vm_entry():
    """Create a test VM entry"""
    os_type = 'windows' if platform.system().lower() == 'windows' else 'linux'
    return VMEntry(
        vm_id="test_vm",
        display_name="Test VM",
        os_type=os_type,
        os_distro=platform.system().lower(),
        env_type="onprem",
        host_or_ip="localhost",
        port=0,
        auth_method="local",
        username="",
        password_or_key="",
        ntp_policy_group="default",
        av_product="",
        log_policy_group="default",
        sudo_password=""
    )


class TestDomainMembershipDetection:
    """Test domain membership detection on different platforms"""
    
    @pytest.mark.skipif(platform.system().lower() != 'windows', reason="Windows only test")
    def test_windows_domain_detection_real(self, test_config, test_vm_entry):
        """Test domain detection on real Windows system"""
        # Create local connection
        connection = LocalAdapter(timeout=30)
        connection.connect()
        
        try:
            # Create Windows probe
            os_probe = WindowsProbe(connection)
            
            # Create check context
            ctx = CheckContext(
                vm=test_vm_entry,
                config=test_config,
                os_probe=os_probe,
                connection=connection
            )
            
            # Execute domain join check
            check = DomainJoinCheck()
            result = check.execute(ctx)
            
            # Verify result structure
            assert result.check_name == 'domain_membership'
            assert result.status in [CheckStatus.NORMAL, CheckStatus.ABNORMAL, CheckStatus.NOT_APPLICABLE]
            assert isinstance(result.details, dict)
            assert 'is_domain_joined' in result.details
            
        finally:
            connection.disconnect()
    
    @pytest.mark.skipif(platform.system().lower() == 'windows', reason="Linux only test")
    def test_linux_domain_detection_real(self, test_config, test_vm_entry):
        """Test domain detection on real Linux system"""
        # Create local connection
        connection = LocalAdapter(timeout=30)
        connection.connect()
        
        try:
            # Create Linux probe
            os_probe = LinuxProbe(connection)
            
            # Create check context
            ctx = CheckContext(
                vm=test_vm_entry,
                config=test_config,
                os_probe=os_probe,
                connection=connection
            )
            
            # Execute domain join check
            check = DomainJoinCheck()
            result = check.execute(ctx)
            
            # Verify result structure
            assert result.check_name == 'domain_membership'
            assert result.status in [CheckStatus.NORMAL, CheckStatus.ABNORMAL, CheckStatus.NOT_APPLICABLE]
            assert isinstance(result.details, dict)
            assert 'is_domain_joined' in result.details
            
        finally:
            connection.disconnect()
    
    def test_domain_joined_windows_mock(self, test_config, test_vm_entry):
        """Test domain-joined Windows VM (mocked)"""
        # Create mock connection
        connection = Mock()
        connection.is_local.return_value = False
        
        # Mock domain-joined response
        connection.execute_command.return_value = CommandResult(
            stdout='PartOfDomain : True\nDomain       : CONTOSO',
            stderr='',
            exit_code=0
        )
        
        # Create Windows probe
        os_probe = WindowsProbe(connection)
        
        # Create check context
        test_vm_entry.os_type = 'windows'
        ctx = CheckContext(
            vm=test_vm_entry,
            config=test_config,
            os_probe=os_probe,
            connection=connection
        )
        
        # Execute check
        check = DomainJoinCheck()
        result = check.execute(ctx)
        
        # Verify domain-joined result
        assert result.status == CheckStatus.NORMAL
        assert result.details['is_domain_joined'] is True
        assert 'domain_name' in result.details
    
    def test_workgroup_windows_mock(self, test_config, test_vm_entry):
        """Test workgroup Windows VM (mocked)"""
        # Create mock connection
        connection = Mock()
        connection.is_local.return_value = False
        
        # Mock workgroup response
        connection.execute_command.return_value = CommandResult(
            stdout='PartOfDomain : False\nWorkgroup    : WORKGROUP',
            stderr='',
            exit_code=0
        )
        
        # Create Windows probe
        os_probe = WindowsProbe(connection)
        
        # Create check context
        test_vm_entry.os_type = 'windows'
        ctx = CheckContext(
            vm=test_vm_entry,
            config=test_config,
            os_probe=os_probe,
            connection=connection
        )
        
        # Execute check
        check = DomainJoinCheck()
        result = check.execute(ctx)
        
        # Verify workgroup result
        assert result.status == CheckStatus.ABNORMAL
        assert result.details['is_domain_joined'] is False
    
    def test_domain_joined_linux_mock(self, test_config, test_vm_entry):
        """Test domain-joined Linux VM (mocked)"""
        # Create mock connection
        connection = Mock()
        connection.is_local.return_value = False
        
        # Mock realm list output (domain-joined)
        connection.execute_command.return_value = CommandResult(
            stdout='contoso.com\n  type: kerberos\n  realm-name: CONTOSO.COM',
            stderr='',
            exit_code=0
        )
        
        # Create Linux probe
        os_probe = LinuxProbe(connection)
        
        # Create check context
        test_vm_entry.os_type = 'linux'
        ctx = CheckContext(
            vm=test_vm_entry,
            config=test_config,
            os_probe=os_probe,
            connection=connection
        )
        
        # Execute check
        check = DomainJoinCheck()
        result = check.execute(ctx)
        
        # Verify domain-joined result
        assert result.status == CheckStatus.NORMAL
        assert result.details['is_domain_joined'] is True
    
    def test_standalone_linux_mock(self, test_config, test_vm_entry):
        """Test standalone Linux VM (mocked)"""
        # Create mock connection
        connection = Mock()
        connection.is_local.return_value = False
        
        # Mock realm list output (no domains)
        connection.execute_command.return_value = CommandResult(
            stdout='',
            stderr='',
            exit_code=0
        )
        
        # Create Linux probe
        os_probe = LinuxProbe(connection)
        
        # Create check context
        test_vm_entry.os_type = 'linux'
        ctx = CheckContext(
            vm=test_vm_entry,
            config=test_config,
            os_probe=os_probe,
            connection=connection
        )
        
        # Execute check
        check = DomainJoinCheck()
        result = check.execute(ctx)
        
        # Verify standalone result
        assert result.status == CheckStatus.ABNORMAL
        assert result.details['is_domain_joined'] is False


class TestDomainMembershipInReport:
    """Test that domain membership is included in reports"""
    
    def test_domain_check_in_check_engine(self, test_config, test_vm_entry):
        """Test that domain check is registered and executed"""
        from vmhealthcheck.checkengine import CheckEngine
        from vmhealthcheck.checks.domain_join_check import DomainJoinCheck
        
        # Create local connection
        connection = LocalAdapter(timeout=30)
        connection.connect()
        
        try:
            # Create OS probe
            if test_vm_entry.os_type == 'windows':
                os_probe = WindowsProbe(connection)
            else:
                os_probe = LinuxProbe(connection)
            
            # Create check engine
            engine = CheckEngine(test_config, connection, os_probe, vm=test_vm_entry)
            
            # Register domain check
            engine.register_check(DomainJoinCheck())
            
            # Run checks
            results = engine.run_all_checks()
            
            # Verify domain check was executed
            assert 'domain_membership' in results
            assert results['domain_membership'].status in [
                CheckStatus.NORMAL, 
                CheckStatus.ABNORMAL, 
                CheckStatus.NOT_APPLICABLE
            ]
            
        finally:
            connection.disconnect()
