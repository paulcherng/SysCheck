"""
Base check module interface
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class CheckContext:
    """Context for check execution"""
    vm: any  # VMEntry
    config: any  # Config
    os_probe: any  # OSProbe
    connection: any  # ConnectionAdapter


class CheckModule(ABC):
    """Abstract base class for check modules"""
    
    @abstractmethod
    def name(self) -> str:
        """
        Return check name
        
        Returns:
            Check name string
        """
        pass
    
    @abstractmethod
    def execute(self, ctx: CheckContext):
        """
        Execute the check and return result
        
        Args:
            ctx: CheckContext with VM, config, os_probe, and connection
            
        Returns:
            CheckResult object
        """
        pass
    
    def can_remediate(self) -> bool:
        """
        Check if this module supports remediation
        
        Returns:
            True if remediation is supported, False otherwise
        """
        return False
    
    def remediate(self, ctx: CheckContext) -> None:
        """
        Perform remediation (if supported)
        
        Args:
            ctx: CheckContext with VM, config, os_probe, and connection
            
        Raises:
            NotImplementedError: If remediation is not supported
        """
        raise NotImplementedError("Remediation not supported")
