#!/usr/bin/env python3
"""
VM Health Checker - Main Entry Point
"""
import logging
import sys
import os
from pathlib import Path
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict

from vmhealthcheck.cli import parse_arguments
from vmhealthcheck.config import load_config
from vmhealthcheck.inventory import VMInventory, VMEntry
from vmhealthcheck.connection.ssh_adapter import SSHAdapter
from vmhealthcheck.connection.winrm_adapter import WinRMAdapter
from vmhealthcheck.connection.azure_adapter import AzureAdapter
from vmhealthcheck.connection.aws_adapter import AWSAdapter
from vmhealthcheck.connection.local_adapter import LocalAdapter
from vmhealthcheck.osprobe.linux_probe import LinuxProbe
from vmhealthcheck.osprobe.windows_probe import WindowsProbe
from vmhealthcheck.checkengine import CheckEngine, CheckResult
from vmhealthcheck.checks.cpu_check import CPUCheck
from vmhealthcheck.checks.memory_check import MemoryCheck
from vmhealthcheck.checks.disk_check import DiskCheck
from vmhealthcheck.checks.ntp_check import NTPCheck
from vmhealthcheck.checks.antivirus_check import AntivirusCheck
from vmhealthcheck.checks.log_retention_check import LogRetentionCheck
from vmhealthcheck.checks.security_update_check import SecurityUpdateCheck
from vmhealthcheck.checks.password_policy_check import PasswordPolicyCheck
from vmhealthcheck.checks.account_management_check import AccountManagementCheck
from vmhealthcheck.checks.domain_join_check import DomainJoinCheck
from vmhealthcheck.reporter import Reporter, VMCheckResult
from vmhealthcheck.remediation import RemediationManager


# Configure logging
logger = logging.getLogger(__name__)


def setup_logging(verbose: bool) -> None:
    """
    Set up Python logging with configurable verbosity
    
    Args:
        verbose: Enable verbose (DEBUG) logging
    """
    log_level = logging.DEBUG if verbose else logging.INFO
    
    # Create formatter that masks sensitive data
    class SensitiveDataFilter(logging.Filter):
        """Filter to mask sensitive data in logs"""
        
        def filter(self, record):
            # Mask password and key fields
            if hasattr(record, 'msg'):
                msg = str(record.msg)
                # Don't log if message contains sensitive keywords
                sensitive_keywords = ['password', 'key_filename', 'password_or_key']
                for keyword in sensitive_keywords:
                    if keyword in msg.lower():
                        # Replace the actual value with asterisks
                        record.msg = self._mask_sensitive_data(msg)
            return True
        
        def _mask_sensitive_data(self, msg: str) -> str:
            """Mask sensitive data in message"""
            # Simple masking - in production, use more sophisticated regex
            import re
            # Mask password=value patterns
            msg = re.sub(r'(password[=:]\s*)([^\s,]+)', r'\1***', msg, flags=re.IGNORECASE)
            # Mask key patterns
            msg = re.sub(r'(key[=:]\s*)([^\s,]+)', r'\1***', msg, flags=re.IGNORECASE)
            return msg
    
    # Configure root logger
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    # Add sensitive data filter to all handlers
    for handler in logging.root.handlers:
        handler.addFilter(SensitiveDataFilter())
    
    logger.info(f"Logging initialized at {'DEBUG' if verbose else 'INFO'} level")


def create_connection_adapter(vm: VMEntry, config):
    """
    Create appropriate connection adapter based on VM type
    
    Args:
        vm: VMEntry with connection details
        config: Config object with timeout settings
        
    Returns:
        ConnectionAdapter instance
        
    Raises:
        ValueError: If env_type or os_type is unsupported
    """
    timeout = config.timeouts.connection_timeout
    
    if vm.env_type == 'onprem':
        if vm.os_type == 'linux':
            logger.debug(f"Creating SSH adapter for {vm.vm_id}")
            return SSHAdapter(timeout=timeout)
        elif vm.os_type == 'windows':
            logger.debug(f"Creating WinRM adapter for {vm.vm_id}")
            return WinRMAdapter(timeout=timeout)
        else:
            raise ValueError(f"Unsupported OS type: {vm.os_type}")
    
    elif vm.env_type == 'azure':
        logger.debug(f"Creating Azure adapter for {vm.vm_id}")
        return AzureAdapter(timeout=timeout)
    
    elif vm.env_type == 'aws':
        logger.debug(f"Creating AWS adapter for {vm.vm_id}")
        return AWSAdapter(timeout=timeout)
    
    else:
        raise ValueError(f"Unsupported environment type: {vm.env_type}")


def create_os_probe(vm: VMEntry, connection):
    """
    Create appropriate OS probe based on OS type
    
    Args:
        vm: VMEntry with OS information
        connection: ConnectionAdapter instance
        
    Returns:
        OSProbe instance
        
    Raises:
        ValueError: If os_type is unsupported
    """
    if vm.os_type == 'linux':
        logger.debug(f"Creating Linux probe for {vm.vm_id}")
        probe = LinuxProbe(connection)
        # Set sudo password if provided
        if vm.sudo_password:
            probe.set_sudo_password(vm.sudo_password)
            logger.debug(f"Sudo password configured for {vm.vm_id}")
        return probe
    elif vm.os_type == 'windows':
        logger.debug(f"Creating Windows probe for {vm.vm_id}")
        return WindowsProbe(connection)
    else:
        raise ValueError(f"Unsupported OS type: {vm.os_type}")


def register_all_checks(engine: CheckEngine) -> None:
    """
    Register all check modules with the check engine
    
    Args:
        engine: CheckEngine instance
    """
    engine.register_check(CPUCheck())
    engine.register_check(MemoryCheck())
    engine.register_check(DiskCheck())
    engine.register_check(NTPCheck())
    engine.register_check(AntivirusCheck())
    engine.register_check(LogRetentionCheck())
    engine.register_check(SecurityUpdateCheck())
    engine.register_check(PasswordPolicyCheck())
    engine.register_check(AccountManagementCheck())
    engine.register_check(DomainJoinCheck())
    
    logger.info("All check modules registered")


def check_single_vm(vm: VMEntry, config, remediation_manager: RemediationManager) -> VMCheckResult:
    """
    Execute all checks on a single VM
    
    Args:
        vm: VMEntry to check
        config: Config object
        remediation_manager: RemediationManager instance
        
    Returns:
        VMCheckResult with all check results
    """
    logger.info(f"Starting checks for VM: {vm.vm_id} ({vm.display_name})")
    
    connection = None
    check_results = {}
    
    try:
        # Create connection adapter
        connection = create_connection_adapter(vm, config)
        
        # Connect to VM
        logger.info(f"Connecting to {vm.vm_id} at {vm.host_or_ip}")
        connection.connect(vm)
        
        # Create OS probe
        os_probe = create_os_probe(vm, connection)
        
        # Create check engine with VM context
        engine = CheckEngine(config, connection, os_probe, vm=vm)
        register_all_checks(engine)
        
        # Run all checks
        logger.info(f"Executing checks on {vm.vm_id}")
        check_results_raw = engine.run_all_checks()
        
        # Process results and attempt remediation if enabled
        for check in engine.checks:
            check_name = check.name()
            result = check_results_raw.get(check_name)
            
            if result:
                # Attempt remediation if check failed
                from vmhealthcheck.checks.base import CheckContext
                ctx = CheckContext(vm=vm, config=config, os_probe=os_probe, connection=connection)
                remediation_error, updated_result = remediation_manager.prompt_and_remediate(check, ctx, result)
                
                # Use updated result if remediation was attempted
                if updated_result:
                    result = updated_result
                
                # Convert CheckResult to dict for storage
                check_results[check_name] = {
                    'status': result.status.value,
                    'message': result.message,
                    'details': result.details
                }
                
                if remediation_error:
                    logger.warning(f"Remediation failed for {check_name} on {vm.vm_id}: {remediation_error}")
        
        logger.info(f"Completed checks for VM: {vm.vm_id}")
        
        # Get hostname from the VM
        try:
            hostname = os_probe.get_hostname()
            logger.debug(f"Retrieved hostname for {vm.vm_id}: {hostname}")
        except Exception as e:
            logger.warning(f"Failed to get hostname for {vm.vm_id}: {e}")
            hostname = "unknown"
        
    except Exception as e:
        hostname = "unknown"
        logger.error(f"Failed to check VM {vm.vm_id}: {e}", exc_info=True)
        # Mark all checks as NOT_APPLICABLE due to connection/execution failure
        check_names = [
            'cpu_usage', 'memory_usage', 'storage_capacity', 'ntp_configuration',
            'antivirus', 'log_retention', 'security_updates', 'password_policy',
            'account_management'
        ]
        for check_name in check_names:
            if check_name not in check_results:
                check_results[check_name] = {
                    'status': 'NOT_APPLICABLE',
                    'message': f'Check failed: {str(e)}',
                    'details': {}
                }
    
    finally:
        # Cleanup connection
        if connection:
            try:
                connection.disconnect()
                logger.debug(f"Disconnected from {vm.vm_id}")
            except Exception as e:
                logger.warning(f"Error disconnecting from {vm.vm_id}: {e}")
    
    # Create VM check result
    return VMCheckResult(
        vm_id=vm.vm_id,
        display_name=vm.display_name,
        hostname=hostname,
        os_type=vm.os_type,
        os_distro=vm.os_distro,
        env_type=vm.env_type,
        timestamp=datetime.now().isoformat(),
        checks=check_results
    )


def run_remote_mode(cli_config, config) -> int:
    """
    Execute remote mode workflow
    
    Args:
        cli_config: CLIConfig from command-line arguments
        config: Config object
        
    Returns:
        Exit code (0 for success, 1 for failure)
    """
    logger.info("Starting remote mode execution")
    
    try:
        # Load VM inventory
        logger.info(f"Loading VM inventory from {cli_config.inventory_file}")
        inventory = VMInventory()
        
        # Determine file format and load
        if cli_config.inventory_file.endswith('.json'):
            inventory.load_from_json(cli_config.inventory_file)
        else:
            inventory.load_from_csv(cli_config.inventory_file)
        
        # Validate inventory
        validation_errors = inventory.validate()
        if validation_errors:
            logger.warning(f"Inventory validation found {len(validation_errors)} errors")
            for error in validation_errors[:5]:  # Show first 5 errors
                logger.warning(f"  - {error}")
        
        if not inventory.vms:
            logger.error("No valid VMs found in inventory")
            return 1
        
        logger.info(f"Loaded {len(inventory.vms)} valid VMs from inventory")
        
        # Create remediation manager
        remediation_manager = RemediationManager(enabled=cli_config.enable_remediation)
        
        # Create reporter
        reporter = Reporter()
        
        # Execute checks on all VMs using ThreadPoolExecutor for concurrency
        max_workers = min(10, len(inventory.vms))  # Limit concurrent checks
        logger.info(f"Executing checks on {len(inventory.vms)} VMs with {max_workers} workers")
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit all VM check tasks
            future_to_vm = {
                executor.submit(check_single_vm, vm, config, remediation_manager): vm
                for vm in inventory.vms
            }
            
            # Collect results as they complete
            for future in as_completed(future_to_vm):
                vm = future_to_vm[future]
                try:
                    result = future.result(timeout=config.timeouts.vm_check_timeout)
                    reporter.add_result(result)
                    logger.info(f"Collected results for VM: {vm.vm_id}")
                except Exception as e:
                    logger.error(f"Failed to get results for VM {vm.vm_id}: {e}")
                    # Add a failed result
                    reporter.add_result(VMCheckResult(
                        vm_id=vm.vm_id,
                        display_name=vm.display_name,
                        hostname="unknown",
                        os_type=vm.os_type,
                        os_distro=vm.os_distro,
                        env_type=vm.env_type,
                        timestamp=datetime.now().isoformat(),
                        checks={}
                    ))
        
        # Generate reports
        logger.info("Generating reports")
        generate_reports(reporter, cli_config)
        
        logger.info("Remote mode execution completed successfully")
        return 0
        
    except Exception as e:
        logger.error(f"Remote mode execution failed: {e}", exc_info=True)
        return 1


def run_local_mode(cli_config, config) -> int:
    """
    Execute local mode workflow
    
    Args:
        cli_config: CLIConfig from command-line arguments
        config: Config object
        
    Returns:
        Exit code (0 for success, 1 for failure)
    """
    logger.info("Starting local mode execution")
    
    try:
        # Detect local OS type
        import platform
        os_type = 'windows' if platform.system().lower() == 'windows' else 'linux'
        os_distro = platform.system().lower()
        
        logger.info(f"Detected local OS: {os_type} ({os_distro})")
        
        # Create local VM entry
        local_vm = VMEntry(
            vm_id='local',
            display_name=platform.node(),
            os_type=os_type,
            os_distro=os_distro,
            env_type='onprem',
            host_or_ip='localhost',
            port=0,
            auth_method='local',
            username='',
            password_or_key='',
            ntp_policy_group='default',
            av_product='',
            log_policy_group='default',
            sudo_password=''
        )
        
        # Create local connection adapter
        connection = LocalAdapter(timeout=config.timeouts.command_timeout)
        connection.connect()
        
        # Create OS probe
        os_probe = create_os_probe(local_vm, connection)
        
        # Create check engine with VM context
        engine = CheckEngine(config, connection, os_probe, vm=local_vm)
        register_all_checks(engine)
        
        # Create remediation manager
        remediation_manager = RemediationManager(enabled=cli_config.enable_remediation)
        
        # Run all checks
        logger.info("Executing checks on local machine")
        check_results_raw = engine.run_all_checks()
        
        # Process results and attempt remediation if enabled
        check_results = {}
        for check in engine.checks:
            check_name = check.name()
            result = check_results_raw.get(check_name)
            
            if result:
                # Attempt remediation if check failed
                from vmhealthcheck.checks.base import CheckContext
                ctx = CheckContext(vm=local_vm, config=config, os_probe=os_probe, connection=connection)
                remediation_error, updated_result = remediation_manager.prompt_and_remediate(check, ctx, result)
                
                # Use updated result if remediation was attempted
                if updated_result:
                    result = updated_result
                
                # Convert CheckResult to dict for storage
                check_results[check_name] = {
                    'status': result.status.value,
                    'message': result.message,
                    'details': result.details
                }
                
                if remediation_error:
                    logger.warning(f"Remediation failed for {check_name}: {remediation_error}")
        
        # Get hostname from the local machine
        try:
            hostname = os_probe.get_hostname()
            logger.debug(f"Retrieved local hostname: {hostname}")
        except Exception as e:
            logger.warning(f"Failed to get local hostname: {e}")
            hostname = platform.node()  # Fallback to platform.node()
        
        # Create VM check result
        vm_result = VMCheckResult(
            vm_id=local_vm.vm_id,
            display_name=local_vm.display_name,
            hostname=hostname,
            os_type=local_vm.os_type,
            os_distro=local_vm.os_distro,
            env_type=local_vm.env_type,
            timestamp=datetime.now().isoformat(),
            checks=check_results
        )
        
        # Create reporter and add result
        reporter = Reporter()
        reporter.add_result(vm_result)
        
        # Generate reports
        logger.info("Generating reports")
        generate_reports(reporter, cli_config)
        
        # Cleanup
        connection.disconnect()
        
        logger.info("Local mode execution completed successfully")
        return 0
        
    except Exception as e:
        logger.error(f"Local mode execution failed: {e}", exc_info=True)
        return 1


def generate_reports(reporter: Reporter, cli_config) -> None:
    """
    Generate reports in requested formats
    
    Args:
        reporter: Reporter with collected results
        cli_config: CLIConfig with output settings
    """
    # Create output directory
    output_dir = Path(cli_config.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Generate timestamp for filenames
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    # Generate requested formats
    for format_type in cli_config.output_formats:
        try:
            if format_type == 'json':
                output_file = output_dir / f'results_{timestamp}.json'
                reporter.generate_json(str(output_file))
                logger.info(f"JSON report saved to: {output_file}")
            
            elif format_type == 'csv':
                output_file = output_dir / f'results_{timestamp}.csv'
                reporter.generate_csv(str(output_file))
                logger.info(f"CSV report saved to: {output_file}")
            
            elif format_type == 'excel':
                output_file = output_dir / f'results_{timestamp}.xlsx'
                reporter.generate_excel(str(output_file))
                logger.info(f"Excel report saved to: {output_file}")
        
        except Exception as e:
            logger.error(f"Failed to generate {format_type} report: {e}")


def main() -> int:
    """
    Main entry point
    
    Returns:
        Exit code (0 for success, 1 for failure)
    """
    try:
        # Parse command-line arguments
        cli_config = parse_arguments()
        
        # Setup logging
        setup_logging(cli_config.verbose)
        
        logger.info("VM Health Checker starting")
        logger.info(f"Mode: {cli_config.mode}")
        logger.info(f"Config file: {cli_config.config_file}")
        logger.info(f"Output directory: {cli_config.output_dir}")
        logger.info(f"Output formats: {', '.join(cli_config.output_formats)}")
        logger.info(f"Remediation enabled: {cli_config.enable_remediation}")
        
        # Load configuration
        config = load_config(cli_config.config_file)
        
        # Execute appropriate workflow
        if cli_config.mode == 'remote':
            return run_remote_mode(cli_config, config)
        else:  # local mode
            return run_local_mode(cli_config, config)
    
    except KeyboardInterrupt:
        logger.warning("Execution interrupted by user")
        return 1
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
