"""
Base OS probe interface and data models
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional


@dataclass
class DiskPartition:
    """Disk partition information"""
    mount_or_drive: str
    usage_percent: float


@dataclass
class AVInfo:
    """Antivirus information"""
    product: str
    def_update_date: datetime
    last_full_scan_date: datetime


@dataclass
class LogRetentionInfo:
    """Log retention information"""
    system_log_days: int
    access_log_days: int


@dataclass
class PasswordPolicy:
    """Password policy settings"""
    min_length: int
    max_age_days: int
    complexity_enabled: bool
    complexity_classes: int


@dataclass
class PasswordPolicyInfo:
    """Password policy information for different account types"""
    privileged_policy: PasswordPolicy
    high_priv_policy: PasswordPolicy


@dataclass
class AccountInfo:
    """Privileged account information"""
    account_name: str
    type: str  # "built_in_privileged", "user_created_admin", "service_account"
    is_shared_suspected: bool
    last_logon: Optional[datetime]
    password_last_set: Optional[datetime]


class OSProbe(ABC):
    """Abstract base class for OS-specific probes"""
    
    def __init__(self, connection):
        """
        Initialize OS probe
        
        Args:
            connection: ConnectionAdapter instance
        """
        self.connection = connection
    
    @abstractmethod
    def get_cpu_usage(self) -> float:
        """
        Get CPU usage percentage
        
        Returns:
            CPU usage as percentage (0-100)
            
        Raises:
            RuntimeError: If unable to retrieve CPU usage
        """
        pass
    
    @abstractmethod
    def get_memory_usage(self) -> float:
        """
        Get memory usage percentage
        
        Returns:
            Memory usage as percentage (0-100)
            
        Raises:
            RuntimeError: If unable to retrieve memory usage
        """
        pass
    
    @abstractmethod
    def get_disk_usage(self) -> List[DiskPartition]:
        """
        Get disk usage for all partitions
        
        Returns:
            List of DiskPartition objects
            
        Raises:
            RuntimeError: If unable to retrieve disk usage
        """
        pass
    
    @abstractmethod
    def get_ntp_servers(self) -> List[str]:
        """
        Get configured NTP servers
        
        Returns:
            List of NTP server addresses
            
        Raises:
            RuntimeError: If unable to retrieve NTP configuration
        """
        pass
    
    @abstractmethod
    def get_av_info(self) -> AVInfo:
        """
        Get antivirus information
        
        Returns:
            AVInfo object with product, update date, and scan date
            
        Raises:
            RuntimeError: If unable to retrieve antivirus information
        """
        pass
    
    @abstractmethod
    def get_log_retention(self) -> LogRetentionInfo:
        """
        Get log retention configuration
        
        Returns:
            LogRetentionInfo with system and access log retention periods
            
        Raises:
            RuntimeError: If unable to retrieve log retention info
        """
        pass
    
    @abstractmethod
    def get_last_security_update(self) -> datetime:
        """
        Get date of last security update
        
        Returns:
            Datetime of last security update
            
        Raises:
            RuntimeError: If unable to retrieve security update information
        """
        pass
    
    @abstractmethod
    def get_password_policy(self) -> PasswordPolicyInfo:
        """
        Get password policy configuration
        
        Returns:
            PasswordPolicyInfo with privileged and high-privilege policies
            
        Raises:
            RuntimeError: If unable to retrieve password policy
        """
        pass
    
    @abstractmethod
    def get_privileged_accounts(self) -> List[AccountInfo]:
        """
        Get list of privileged accounts
        
        Returns:
            List of AccountInfo objects
            
        Raises:
            RuntimeError: If unable to retrieve account information
        """
        pass
    
    @abstractmethod
    def get_hostname(self) -> str:
        """
        Get system hostname
        
        Returns:
            Hostname as string, or "unknown" if unable to retrieve
        """
        pass
