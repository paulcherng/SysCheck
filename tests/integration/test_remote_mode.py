"""
Integration tests for remote mode execution
"""
import pytest
import tempfile
import shutil
import json
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

from vmhealthcheck.config import Config, ThresholdConfig, NTPConfig, PasswordPolicyConfig, TimeoutConfig
from vmhealthcheck.inventory import VMInventory, VMEntry
from vmhealthcheck.connection.ssh_adapter import SSHAdapter
from vmhealthcheck.connection.base import CommandResult
from vmhealthcheck.osprobe.linux_probe import LinuxProbe
from vmhealthcheck.checkengine import CheckEngine, CheckStatus
from vmhealthcheck.checks.cpu_check import CPUCheck
from vmhealthcheck.checks.memory_check import MemoryCheck
from vmhealthcheck.reporter import Reporter, VMCheckResult
from datetime import datetime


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
def temp_inventory_dir():
    """Create a temporary directory for inventory 