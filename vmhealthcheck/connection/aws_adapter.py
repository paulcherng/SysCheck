"""
AWS connection adapter using Systems Manager (SSM)
"""
import logging
import time
import boto3
from botocore.exceptions import ClientError
from .base import ConnectionAdapter, CommandResult


logger = logging.getLogger(__name__)


class AWSAdapter(ConnectionAdapter):
    """AWS SSM connection adapter"""
    
    def __init__(self, timeout: int = 60):
        """
        Initialize AWS adapter
        
        Args:
            timeout: Command timeout in seconds
        """
        self.timeout = timeout
        self.ssm_client = None
        self.ec2_client = None
        self.vm = None
        self.instance_id = None
        self.region = None
    
    def connect(self, vm) -> None:
        """
        Initialize AWS connection
        
        Args:
            vm: VMEntry object with AWS EC2 details
                 host_or_ip should contain: region/instance_id
            
        Raises:
            ConnectionError: If connection fails
        """
        self.vm = vm
        
        try:
            # Parse AWS instance identifier from host_or_ip
            # Expected format: region/instance_id
            parts = vm.host_or_ip.split('/')
            if len(parts) != 2:
                raise ValueError(
                    "AWS instance identifier must be in format: region/instance_id"
                )
            
            self.region, self.instance_id = parts
            
            logger.info(f"Connecting to AWS EC2 instance: {self.instance_id} in {self.region}")
            
            # Initialize AWS clients
            self.ssm_client = boto3.client('ssm', region_name=self.region)
            self.ec2_client = boto3.client('ec2', region_name=self.region)
            
            # Verify instance exists and SSM agent is running
            response = self.ec2_client.describe_instances(InstanceIds=[self.instance_id])
            if not response['Reservations']:
                raise ValueError(f"Instance {self.instance_id} not found")
            
            instance = response['Reservations'][0]['Instances'][0]
            logger.info(f"Successfully connected to AWS EC2 instance: {instance.get('InstanceId')}")
            
        except ClientError as e:
            logger.error(f"AWS API error: {e}")
            raise ConnectionError(f"AWS connection failed: {e}")
        except Exception as e:
            logger.error(f"Failed to connect to AWS instance: {e}")
            raise ConnectionError(f"AWS connection failed: {e}")
    
    def execute_command(self, cmd: str) -> CommandResult:
        """
        Execute command via AWS SSM
        
        Args:
            cmd: Command to execute (bash for Linux, PowerShell for Windows)
            
        Returns:
            CommandResult with stdout, stderr, exit_code
            
        Raises:
            RuntimeError: If command execution fails
        """
        if not self.ssm_client:
            raise RuntimeError("Not connected. Call connect() first.")
        
        try:
            logger.debug(f"Executing SSM command on {self.instance_id}: {cmd}")
            
            # Determine document name based on OS type
            if self.vm.os_type == 'windows':
                document_name = 'AWS-RunPowerShellScript'
            else:
                document_name = 'AWS-RunShellScript'
            
            # Send command via SSM
            response = self.ssm_client.send_command(
                InstanceIds=[self.instance_id],
                DocumentName=document_name,
                Parameters={'commands': [cmd]},
                TimeoutSeconds=self.timeout
            )
            
            command_id = response['Command']['CommandId']
            
            # Wait for command to complete
            max_attempts = 30
            attempt = 0
            while attempt < max_attempts:
                time.sleep(2)
                attempt += 1
                
                try:
                    result = self.ssm_client.get_command_invocation(
                        CommandId=command_id,
                        InstanceId=self.instance_id
                    )
                    
                    status = result['Status']
                    if status in ['Success', 'Failed', 'TimedOut', 'Cancelled']:
                        stdout_text = result.get('StandardOutputContent', '')
                        stderr_text = result.get('StandardErrorContent', '')
                        exit_code = result.get('ResponseCode', -1)
                        
                        logger.debug(f"SSM command completed with status: {status}")
                        
                        return CommandResult(
                            stdout=stdout_text,
                            stderr=stderr_text,
                            exit_code=exit_code,
                            error=None
                        )
                except ClientError as e:
                    if e.response['Error']['Code'] == 'InvocationDoesNotExist':
                        continue
                    raise
            
            # Timeout waiting for command
            logger.error(f"Timeout waiting for SSM command to complete")
            return CommandResult(
                stdout="",
                stderr="Timeout waiting for command to complete",
                exit_code=-1,
                error=TimeoutError("Command execution timeout")
            )
            
        except ClientError as e:
            logger.error(f"AWS SSM command execution failed: {e}")
            return CommandResult(
                stdout="",
                stderr=str(e),
                exit_code=-1,
                error=e
            )
        except Exception as e:
            logger.error(f"SSM command execution failed: {e}")
            return CommandResult(
                stdout="",
                stderr=str(e),
                exit_code=-1,
                error=e
            )
    
    def disconnect(self) -> None:
        """Close AWS connection"""
        if self.ssm_client:
            try:
                logger.info(f"Disconnected from AWS instance: {self.instance_id}")
            except Exception as e:
                logger.warning(f"Error during disconnect: {e}")
            finally:
                self.ssm_client = None
                self.ec2_client = None
    
    def is_local(self) -> bool:
        """Check if this is a local connection"""
        return False
