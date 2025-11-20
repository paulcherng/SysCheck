"""
Local connection adapter for local mode execution
"""
import logging
import platform
import subprocess
from .base import ConnectionAdapter, CommandResult


logger = logging.getLogger(__name__)


class LocalAdapter(ConnectionAdapter):
    """Local command execution adapter"""
    
    def __init__(self, timeout: int = 60):
        """
        Initialize local adapter
        
        Args:
            timeout: Command timeout in seconds
        """
        self.timeout = timeout
        self.os_type = None
        self.is_windows = platform.system().lower() == 'windows'
    
    def connect(self, vm=None) -> None:
        """
        Initialize local connection (detect OS type)
        
        Args:
            vm: Not used for local adapter (optional)
        """
        self.os_type = 'windows' if self.is_windows else 'linux'
        logger.info(f"Local adapter initialized for {self.os_type}")
    
    def execute_command(self, cmd: str) -> CommandResult:
        """
        Execute command locally
        
        Args:
            cmd: Command to execute
            
        Returns:
            CommandResult with stdout, stderr, exit_code
        """
        try:
            logger.debug(f"Executing local command: {cmd}")
            
            if self.is_windows:
                # Execute via PowerShell on Windows
                result = subprocess.run(
                    ['powershell', '-Command', cmd],
                    capture_output=True,
                    text=True,
                    timeout=self.timeout,
                    encoding='utf-8',
                    errors='replace'
                )
            else:
                # Execute via bash on Linux
                result = subprocess.run(
                    ['bash', '-c', cmd],
                    capture_output=True,
                    text=True,
                    timeout=self.timeout,
                    encoding='utf-8',
                    errors='replace'
                )
            
            logger.debug(f"Command completed with exit code {result.returncode}")
            
            return CommandResult(
                stdout=result.stdout,
                stderr=result.stderr,
                exit_code=result.returncode,
                error=None
            )
            
        except subprocess.TimeoutExpired as e:
            logger.error(f"Command execution timed out after {self.timeout} seconds")
            return CommandResult(
                stdout="",
                stderr=f"Command timed out after {self.timeout} seconds",
                exit_code=-1,
                error=e
            )
        except Exception as e:
            logger.error(f"Local command execution failed: {e}")
            return CommandResult(
                stdout="",
                stderr=str(e),
                exit_code=-1,
                error=e
            )
    
    def disconnect(self) -> None:
        """No cleanup needed for local adapter"""
        logger.debug("Local adapter disconnected (no-op)")
    
    def is_local(self) -> bool:
        """Check if this is a local connection"""
        return True
