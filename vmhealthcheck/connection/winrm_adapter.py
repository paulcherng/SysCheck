"""
WinRM connection adapter for Windows VMs
"""
import logging
import winrm
from .base import ConnectionAdapter, CommandResult


logger = logging.getLogger(__name__)


class WinRMAdapter(ConnectionAdapter):
    """WinRM connection adapter using pywinrm"""
    
    def __init__(self, timeout: int = 30):
        """
        Initialize WinRM adapter
        
        Args:
            timeout: Connection and command timeout in seconds
        """
        self.timeout = timeout
        self.session: winrm.Session = None
        self.vm = None
    
    def connect(self, vm) -> None:
        """
        Establish WinRM connection to Windows VM
        
        Args:
            vm: VMEntry object with connection details
            
        Raises:
            ConnectionError: If connection fails
        """
        self.vm = vm
        
        try:
            # Construct WinRM endpoint URL (prefer HTTPS)
            port = vm.port if vm.port else 5986  # Default HTTPS port
            endpoint = f"https://{vm.host_or_ip}:{port}/wsman"
            
            logger.info(f"Connecting to {vm.host_or_ip} via WinRM (HTTPS)")
            
            # Create WinRM session
            # For domain accounts, username should be in format: DOMAIN\username
            self.session = winrm.Session(
                endpoint,
                auth=(vm.username, vm.password_or_key),
                server_cert_validation='ignore',  # In production, should validate certificates
                operation_timeout_sec=self.timeout,
                read_timeout_sec=self.timeout
            )
            
            # Test connection with a simple command
            result = self.session.run_cmd('echo test')
            if result.status_code != 0:
                raise ConnectionError("WinRM connection test failed")
            
            logger.info(f"Successfully connected to {vm.host_or_ip}")
            
        except Exception as e:
            logger.error(f"Failed to connect to {vm.host_or_ip} via WinRM: {e}")
            # Try HTTP as fallback
            try:
                port = 5985  # Default HTTP port
                endpoint = f"http://{vm.host_or_ip}:{port}/wsman"
                logger.info(f"Retrying connection to {vm.host_or_ip} via WinRM (HTTP)")
                
                self.session = winrm.Session(
                    endpoint,
                    auth=(vm.username, vm.password_or_key),
                    operation_timeout_sec=self.timeout,
                    read_timeout_sec=self.timeout
                )
                
                result = self.session.run_cmd('echo test')
                if result.status_code != 0:
                    raise ConnectionError("WinRM connection test failed")
                
                logger.info(f"Successfully connected to {vm.host_or_ip} via HTTP")
                
            except Exception as e2:
                logger.error(f"WinRM connection failed (both HTTPS and HTTP): {e2}")
                raise ConnectionError(f"WinRM connection failed: {e2}")
    
    def execute_command(self, cmd: str) -> CommandResult:
        """
        Execute PowerShell command via WinRM
        
        Args:
            cmd: PowerShell command to execute
            
        Returns:
            CommandResult with stdout, stderr, exit_code
            
        Raises:
            RuntimeError: If command execution fails
        """
        if not self.session:
            raise RuntimeError("Not connected. Call connect() first.")
        
        try:
            logger.debug(f"Executing PowerShell command on {self.vm.host_or_ip}: {cmd}")
            
            # Execute PowerShell command
            result = self.session.run_ps(cmd)
            
            stdout_text = result.std_out.decode('utf-8', errors='replace') if result.std_out else ""
            stderr_text = result.std_err.decode('utf-8', errors='replace') if result.std_err else ""
            
            logger.debug(f"Command completed with exit code {result.status_code}")
            
            return CommandResult(
                stdout=stdout_text,
                stderr=stderr_text,
                exit_code=result.status_code,
                error=None
            )
            
        except Exception as e:
            logger.error(f"WinRM command execution failed: {e}")
            return CommandResult(
                stdout="",
                stderr=str(e),
                exit_code=-1,
                error=e
            )
    
    def disconnect(self) -> None:
        """Close WinRM connection"""
        if self.session:
            try:
                # WinRM sessions don't need explicit cleanup
                logger.info(f"Disconnected from {self.vm.host_or_ip if self.vm else 'VM'}")
            except Exception as e:
                logger.warning(f"Error during disconnect: {e}")
            finally:
                self.session = None
    
    def is_local(self) -> bool:
        """Check if this is a local connection"""
        return False
