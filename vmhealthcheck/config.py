"""
Configuration management for VM Health Checker
"""
import logging
import yaml
from dataclasses import dataclass, field
from typing import List
from pathlib import Path


logger = logging.getLogger(__name__)


@dataclass
class ThresholdConfig:
    """Resource usage and compliance thresholds"""
    cpu_usage_percent: float = 95.0
    memory_usage_percent: float = 95.0
    disk_usage_percent: float = 95.0
    av_definition_age_days: int = 3
    av_scan_age_days: int = 30
    security_update_age_days: int = 60
    log_retention_days: int = 180


@dataclass
class NTPConfig:
    """NTP server configuration"""
    approved_servers: List[str] = field(default_factory=lambda: [
        "NTP.iead.local",
        "watch.stdtime.gov.tw"
    ])
    pattern_matches: List[str] = field(default_factory=lambda: [
        "IEDC*.iead.local"
    ])


@dataclass
class PasswordPolicyConfig:
    """Password policy requirements"""
    privileged_min_length: int = 12
    high_privilege_min_length: int = 8
    max_password_age_days: int = 90
    complexity_classes_required: int = 3


@dataclass
class TimeoutConfig:
    """Timeout settings in seconds"""
    connection_timeout: int = 30
    command_timeout: int = 60
    vm_check_timeout: int = 600


@dataclass
class Config:
    """Main configuration"""
    thresholds: ThresholdConfig = field(default_factory=ThresholdConfig)
    ntp_servers: NTPConfig = field(default_factory=NTPConfig)
    password_policy: PasswordPolicyConfig = field(default_factory=PasswordPolicyConfig)
    timeouts: TimeoutConfig = field(default_factory=TimeoutConfig)


def load_config(config_file: str) -> Config:
    """
    Load configuration from YAML file with default fallback
    
    Args:
        config_file: Path to YAML configuration file
        
    Returns:
        Config: Configuration object with loaded or default values
    """
    config_path = Path(config_file)
    
    # Start with default configuration
    config = Config()
    
    # If file doesn't exist, log warning and return defaults
    if not config_path.exists():
        logger.warning(f"Configuration file not found: {config_file}. Using default values.")
        return config
    
    try:
        # Load YAML file
        with open(config_path, 'r', encoding='utf-8') as f:
            yaml_data = yaml.safe_load(f)
        
        if not yaml_data:
            logger.warning(f"Configuration file is empty: {config_file}. Using default values.")
            return config
        
        # Parse thresholds
        if 'thresholds' in yaml_data:
            thresholds_data = yaml_data['thresholds']
            config.thresholds = ThresholdConfig(
                cpu_usage_percent=thresholds_data.get('cpu_usage_percent', 95.0),
                memory_usage_percent=thresholds_data.get('memory_usage_percent', 95.0),
                disk_usage_percent=thresholds_data.get('disk_usage_percent', 95.0),
                av_definition_age_days=thresholds_data.get('av_definition_age_days', 3),
                av_scan_age_days=thresholds_data.get('av_scan_age_days', 30),
                security_update_age_days=thresholds_data.get('security_update_age_days', 60),
                log_retention_days=thresholds_data.get('log_retention_days', 180)
            )
        
        # Parse NTP servers
        if 'ntp_servers' in yaml_data:
            ntp_data = yaml_data['ntp_servers']
            config.ntp_servers = NTPConfig(
                approved_servers=ntp_data.get('approved_servers', config.ntp_servers.approved_servers),
                pattern_matches=ntp_data.get('pattern_matches', config.ntp_servers.pattern_matches)
            )
        
        # Parse password policy
        if 'password_policy' in yaml_data:
            pwd_data = yaml_data['password_policy']
            config.password_policy = PasswordPolicyConfig(
                privileged_min_length=pwd_data.get('privileged_min_length', 12),
                high_privilege_min_length=pwd_data.get('high_privilege_min_length', 8),
                max_password_age_days=pwd_data.get('max_password_age_days', 90),
                complexity_classes_required=pwd_data.get('complexity_classes_required', 3)
            )
        
        # Parse timeouts
        if 'timeouts' in yaml_data:
            timeout_data = yaml_data['timeouts']
            config.timeouts = TimeoutConfig(
                connection_timeout=timeout_data.get('connection_timeout', 30),
                command_timeout=timeout_data.get('command_timeout', 60),
                vm_check_timeout=timeout_data.get('vm_check_timeout', 600)
            )
        
        logger.info(f"Configuration loaded successfully from {config_file}")
        
        # Validate configuration
        validation_errors = validate_config(config)
        if validation_errors:
            for error in validation_errors:
                logger.error(f"Configuration validation error: {error}")
            raise ValueError(f"Invalid configuration: {', '.join(validation_errors)}")
        
        return config
        
    except yaml.YAMLError as e:
        logger.error(f"Failed to parse YAML configuration file {config_file}: {e}")
        logger.warning("Using default configuration values")
        return Config()
    except Exception as e:
        logger.error(f"Error loading configuration file {config_file}: {e}")
        logger.warning("Using default configuration values")
        return Config()


def validate_config(config: Config) -> List[str]:
    """
    Validate configuration values
    
    Args:
        config: Configuration to validate
        
    Returns:
        List of validation error messages (empty if valid)
    """
    errors = []
    
    # Validate thresholds
    if not (0 < config.thresholds.cpu_usage_percent <= 100):
        errors.append("cpu_usage_percent must be between 0 and 100")
    if not (0 < config.thresholds.memory_usage_percent <= 100):
        errors.append("memory_usage_percent must be between 0 and 100")
    if not (0 < config.thresholds.disk_usage_percent <= 100):
        errors.append("disk_usage_percent must be between 0 and 100")
    if config.thresholds.av_definition_age_days < 0:
        errors.append("av_definition_age_days must be non-negative")
    if config.thresholds.av_scan_age_days < 0:
        errors.append("av_scan_age_days must be non-negative")
    if config.thresholds.security_update_age_days < 0:
        errors.append("security_update_age_days must be non-negative")
    if config.thresholds.log_retention_days < 0:
        errors.append("log_retention_days must be non-negative")
    
    # Validate NTP servers
    if not config.ntp_servers.approved_servers:
        errors.append("At least one approved NTP server must be specified")
    
    # Validate password policy
    if config.password_policy.privileged_min_length < 1:
        errors.append("privileged_min_length must be at least 1")
    if config.password_policy.high_privilege_min_length < 1:
        errors.append("high_privilege_min_length must be at least 1")
    if config.password_policy.max_password_age_days < 1:
        errors.append("max_password_age_days must be at least 1")
    if not (1 <= config.password_policy.complexity_classes_required <= 4):
        errors.append("complexity_classes_required must be between 1 and 4")
    
    # Validate timeouts
    if config.timeouts.connection_timeout < 1:
        errors.append("connection_timeout must be at least 1 second")
    if config.timeouts.command_timeout < 1:
        errors.append("command_timeout must be at least 1 second")
    if config.timeouts.vm_check_timeout < 1:
        errors.append("vm_check_timeout must be at least 1 second")
    
    return errors
