"""
Unit tests for configuration loading
"""
import pytest
import tempfile
import os
from pathlib import Path
from vmhealthcheck.config import Config, load_config


def test_load_valid_config():
    """Test loading a valid configuration file"""
    config_content = """
thresholds:
  cpu_usage_percent: 90
  memory_usage_percent: 85
  disk_usage_percent: 95

ntp:
  approved_servers:
    - "NTP.iead.local"
    - "watch.stdtime.gov.tw"

password_policy:
  privileged:
    min_length: 12
    max_age_days: 90
    complexity_classes: 3
  high_privilege:
    min_length: 8
    max_age_days: 90
    complexity_classes: 3

timeouts:
  connection_timeout: 30
  command_timeout: 60
  vm_check_timeout: 600
"""
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        f.write(config_content)
        config_file = f.name
    
    try:
        config = load_config(config_file)
        
        assert config is not None
        assert config.thresholds.cpu_usage_percent == 90
        assert config.thresholds.memory_usage_percent == 85
        assert config.thresholds.disk_usage_percent == 95
        assert "NTP.iead.local" in config.ntp.approved_servers
        assert config.password_policy.privileged.min_length == 12
        assert config.timeouts.connection_timeout == 30
    finally:
        os.unlink(config_file)


def test_load_config_with_defaults():
    """Test that missing values use defaults"""
    config_content = """
thresholds:
  cpu_usage_percent: 90
"""
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        f.write(config_content)
        config_file = f.name
    
    try:
        config = load_config(config_file)
        
        # Should use default values for missing fields
        assert config.thresholds.memory_usage_percent == 95  # default
        assert config.thresholds.disk_usage_percent == 95  # default
    finally:
        os.unlink(config_file)


def test_load_nonexistent_config():
    """Test loading a non-existent configuration file"""
    config = load_config("nonexistent_config.yaml")
    
    # Should return default config
    assert config is not None
    assert config.thresholds.cpu_usage_percent == 95  # default


def test_load_invalid_yaml():
    """Test loading an invalid YAML file"""
    config_content = """
invalid: yaml: content:
  - broken
    indentation
"""
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        f.write(config_content)
        config_file = f.name
    
    try:
        config = load_config(config_file)
        
        # Should return default config on error
        assert config is not None
        assert config.thresholds.cpu_usage_percent == 95  # default
    finally:
        os.unlink(config_file)


def test_config_validation():
    """Test configuration validation"""
    config_content = """
thresholds:
  cpu_usage_percent: 150  # Invalid: > 100
  memory_usage_percent: -10  # Invalid: < 0
"""
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        f.write(config_content)
        config_file = f.name
    
    try:
        config = load_config(config_file)
        
        # Should clamp or use defaults for invalid values
        assert config is not None
        assert 0 <= config.thresholds.cpu_usage_percent <= 100
        assert 0 <= config.thresholds.memory_usage_percent <= 100
    finally:
        os.unlink(config_file)
