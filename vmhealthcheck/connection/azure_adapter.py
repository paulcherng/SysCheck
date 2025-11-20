"""
Azure connection adapter using Azure Run Command
"""
import logging
import time
from azure.identity import DefaultAzureCredential
from azure.mgmt.compute import ComputeManagementClient
from .base import ConnectionAdapter, CommandResult


logger = logging.getLogger(__name__)


class AzureAdapter(ConnectionAdapter):
    """Azure Run Command adapter"""
    
    def __init__(self, timeout: int = 60):
        """
        Initialize Azure adapter
        
        Args:
            timeout: Command timeout in seconds
        """
        self.timeout = timeout
        self.client: ComputeManagementClient = None
        self.vm = None
        self.subscription_id = None
        self.resource_group = None
        self.vm_name = None
    
    def connect(self, vm) -> None:
        """
        Initialize Azure connection
        
        Args:
            vm: VMEntry object with Azure VM details
                 host_or_ip should contain: subscription_id/resource_group/vm_name
            
        Raises:
            ConnectionError: If connection fails
        """
        self.vm = vm
        
        try:
            # Parse Azure VM identifier from host_or_ip
            # Expected format: subscription_id/resource_group/vm_name
            parts = vm.host_or_ip.split('/')
            if len(parts) != 3:
                raise ValueError(
                    "Azure VM identifier must be in format: subscription_id/resource_group/vm_name"
                )
            
            self.subscription_id, self.resource_group, self.vm_name = parts
            
            logger.info(f"Connecting to Azure VM: {self.vm_name} in {self.resource_group}")
            
            # Initialize Azure credentials
            credential = DefaultAzureCredential()
            
            # Create compute management client
            self.client = ComputeManagementClient(credential, self.subscription_id)
            
            # Verify VM exists
            vm_info = self.client.virtual_machines.get(self.resource_group, self.vm_name)
            logger.info(f"Successfully connected to Azure VM: {vm_info.name}")
            
        except Exception as e:
            logger.error(f"Failed to connect to Azure VM: {e}")
            raise ConnectionError(f"Azure connection failed: {e}")
    
    def execute_command(self, cmd: str) -> CommandResult:
        """
        Execute command via Azure Run Command
        
        Args:
            cmd: Command to execute (bash for Linux, PowerShell for Windows)
            
        Returns:
            CommandResult with stdout, stderr, exit_code
            
        Raises:
            RuntimeError: If command execution fails
        """
        if not self.client:
            raise RuntimeError("Not connected. Call connect() first.")
        
        try:
            logger.debug(f"Executing Azure Run Command on {self.vm_name}: {cmd}")
            
            # Determine command ID based on OS type
            if self.vm.os_type == 'windows':
                command_id = 'RunPowerShellScript'
            else:
                command_id = 'RunShellScript'
            
            # Execute run command
            poller = self.client.virtual_machines.begin_run_command(
                resource_group_name=self.resource_group,
                vm_name=self.vm_name,
                parameters={
                    'command_id': command_id,
                    'script': [cmd],
                    'timeout_in_seconds': self.timeout
                }
            )
            
            # Wait for command to complete
            result = poller.result()
            
            # Extract output
            stdout_text = ""
            stderr_text = ""
            exit_code = 0
            
            if result.value:
                for output in result.value:
                    if output.code == 'ComponentStatus/StdOut/succeeded':
                        stdout_text = output.message
                    elif output.code == 'ComponentStatus/StdErr/succeeded':
                        stderr_text = output.message
            
            logger.debug(f"Azure Run Command completed")
            
            return CommandResult(
                stdout=stdout_text,
                stderr=stderr_text,
                exit_code=exit_code,
                error=None
            )
            
        except Exception as e:
            logger.error(f"Azure Run Command execution failed: {e}")
            return CommandResult(
                stdout="",
                stderr=str(e),
                exit_code=-1,
                error=e
            )
    
    def disconnect(self) -> None:
        """Close Azure connection"""
        if self.client:
            try:
                logger.info(f"Disconnected from Azure VM: {self.vm_name}")
            except Exception as e:
                logger.warning(f"Error during disconnect: {e}")
            finally:
                self.client = None
    
    def is_local(self) -> bool:
        """Check if this is a local connection"""
        return False
