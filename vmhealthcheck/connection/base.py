"""
Base connection adapter interface
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class CommandResult:
    """Result of command execution"""
    stdout: str
    stderr: str
    exit_code: int
    error: Optional[Exception] = None


class ConnectionAdapter(ABC):
    """Abstract base class for connection adapters"""
    
    @abstractmethod
    def connect(self, vm) -> None:
        """
        Establish connection to VM
        
        Args:
            vm: VMEntry object with connection details
            
        Raises:
            ConnectionError: If connection fails
        """
        pass
    
    @abstractmethod
    def execute_command(self, cmd: str) -> CommandResult:
        """
        Execute command and return result
        
        Args:
            cmd: Command to execute
            
        Returns:
            CommandResult with stdout, stderr, exit_code
            
        Raises:
            RuntimeError: If command execution fails
        """
        pass
    
    @abstractmethod
    def disconnect(self) -> None:
        """
        Close connection and cleanup resources
        """
        pass
    
    @abstractmethod
    def is_local(self) -> bool:
        """
        Check if this is a local connection
        
        Returns:
            True if local, False if remote
        """
        pass
