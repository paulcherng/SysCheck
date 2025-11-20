"""
SSH connection adapter for Linux VMs
"""
import logging
import paramiko
from pathlib import Path
from .base import ConnectionAdapter, CommandResult


logger = logging.getLogger(__name__)


class SSHAdapter(ConnectionAdapter):
    """SSH connection adapter using paramiko"""
    
    def __init__(self, timeout: int = 30):
        """
        Initialize SSH adapter
        
        Args:
            timeout: Connection and command timeout in seconds
        """
        self.timeout = timeout
        self.client: paramiko.SSHClient = None
        self.vm = None
    
    def connect(self, vm) -> None:
        """
        Establish SSH connection to VM
        
        Args:
            vm: VMEntry object with connection details
            
        Raises:
            ConnectionError: If connection fails
        """
        self.vm = vm
        
        try:
            self.client = paramiko.SSHClient()
            self.client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            
            # Determine authentication method
            if vm.auth_method == 'ssh_key':
                # Use SSH key authentication
                key_path = Path(vm.password_or_key)
                if not key_path.exists():
                    raise FileNotFoundError(f"SSH key file not found: {vm.password_or_key}")
                
                logger.info(f"Connecting to {vm.host_or_ip} using SSH key authentication")
                self.client.connect(
                    hostname=vm.host_or_ip,
                    port=vm.port if vm.port else 22,
                    username=vm.username,
                    key_filename=str(key_path),
                    timeout=self.timeout,
                    banner_timeout=self.timeout
                )
            else:
                # Use password authentication
                logger.info(f"Connecting to {vm.host_or_ip} using password authentication")
                self.client.connect(
                    hostname=vm.host_or_ip,
                    port=vm.port if vm.port else 22,
                    username=vm.username,
                    password=vm.password_or_key,
                    timeout=self.timeout,
                    banner_timeout=self.timeout
                )
            
            logger.info(f"Successfully connected to {vm.host_or_ip}")
            
        except paramiko.AuthenticationException as e:
            logger.error(f"Authentication failed for {vm.host_or_ip}: {e}")
            raise ConnectionError(f"SSH authentication failed: {e}")
        except paramiko.SSHException as e:
            logger.error(f"SSH connection failed for {vm.host_or_ip}: {e}")
            raise ConnectionError(f"SSH connection failed: {e}")
        except Exception as e:
            logger.error(f"Failed to connect to {vm.host_or_ip}: {e}")
            raise ConnectionError(f"Connection failed: {e}")
    
    def execute_command(self, cmd: str) -> CommandResult:
        """
        Execute command via SSH
        
        Args:
            cmd: Command to execute
            
        Returns:
            CommandResult with stdout, stderr, exit_code
            
        Raises:
            RuntimeError: If command execution fails
        """
        if not self.client:
            raise RuntimeError("Not connected. Call connect() first.")
        
        try:
            logger.debug(f"Executing command on {self.vm.host_or_ip}: {cmd}")
            
            stdin, stdout, stderr = self.client.exec_command(
                cmd,
                timeout=self.timeout
            )
            
            # Read output
            stdout_text = stdout.read().decode('utf-8', errors='replace')
            stderr_text = stderr.read().decode('utf-8', errors='replace')
            exit_code = stdout.channel.recv_exit_status()
            
            logger.debug(f"Command completed with exit code {exit_code}")
            
            return CommandResult(
                stdout=stdout_text,
                stderr=stderr_text,
                exit_code=exit_code,
                error=None
            )
            
        except paramiko.SSHException as e:
            logger.error(f"SSH command execution failed: {e}")
            return CommandResult(
                stdout="",
                stderr=str(e),
                exit_code=-1,
                error=e
            )
        except Exception as e:
            logger.error(f"Command execution failed: {e}")
            return CommandResult(
                stdout="",
                stderr=str(e),
                exit_code=-1,
                error=e
            )
    
    def disconnect(self) -> None:
        """Close SSH connection"""
        if self.client:
            try:
                self.client.close()
                logger.info(f"Disconnected from {self.vm.host_or_ip if self.vm else 'VM'}")
            except Exception as e:
                logger.warning(f"Error during disconnect: {e}")
            finally:
                self.client = None
    
    def is_local(self) -> bool:
        """Check if this is a local connection"""
        return False
