"""
Security update check module
"""
import logging
from datetime import datetime
from ..checkengine import CheckResult, CheckStatus
from .base import CheckModule, CheckContext
from ..sudo_helper import get_sudo_prefix


logger = logging.getLogger(__name__)


class SecurityUpdateCheck(CheckModule):
    """Security update compliance check"""
    
    def name(self) -> str:
        """Return check name"""
        return "security_updates"
    
    def execute(self, ctx: CheckContext) -> CheckResult:
        """
        Execute security update check
        
        Args:
            ctx: CheckContext with configuration and OS probe
            
        Returns:
            CheckResult with security update status
        """
        try:
            # Get last security update date from OS probe
            last_update = ctx.os_probe.get_last_security_update()
            
            # Get threshold from configuration (60 days)
            threshold = ctx.config.thresholds.security_update_age_days
            
            # Calculate age in days
            now = datetime.now()
            age_days = (now - last_update).days
            
            # Determine status
            if age_days <= threshold:
                status = CheckStatus.NORMAL
                message = f"Security updates compliant. Last update: {last_update.strftime('%Y-%m-%d')} ({age_days} days ago, threshold: {threshold} days)"
            else:
                status = CheckStatus.ABNORMAL
                message = f"Security updates non-compliant. Last update: {last_update.strftime('%Y-%m-%d')} ({age_days} days ago, exceeds threshold: {threshold} days)"
            
            return CheckResult(
                check_name=self.name(),
                status=status,
                details={
                    "last_security_update_date": last_update.strftime('%Y-%m-%d'),
                    "age_days": age_days,
                    "threshold": threshold
                },
                message=message
            )
            
        except Exception as e:
            logger.error(f"Security update check failed: {e}")
            return CheckResult(
                check_name=self.name(),
                status=CheckStatus.NOT_APPLICABLE,
                details={},
                message=f"Unable to check security updates: {str(e)}",
                error=e
            )
    
    def can_remediate(self) -> bool:
        """This check supports remediation"""
        return True
    
    def remediate(self, ctx: CheckContext) -> None:
        """
        Trigger security update installation
        
        Args:
            ctx: CheckContext with connection and VM info
        """
        logger.info(f"Triggering security update installation on {ctx.vm.vm_id}")
        
        # Determine OS type and execute appropriate update command
        if ctx.vm.os_type == 'windows':
            # Windows Update
            cmd = "Install-WindowsUpdate -AcceptAll -AutoReboot"
            logger.info("Executing Windows Update")
        else:
            # Linux - get sudo prefix with password if available
            sudo_prefix = get_sudo_prefix(ctx.vm.sudo_password)
            
            # Determine package manager
            if ctx.vm.os_distro in ['ubuntu', 'debian']:
                cmd = f"{sudo_prefix} apt-get update && {sudo_prefix} apt-get upgrade -y"
            elif ctx.vm.os_distro in ['centos', 'redhat', 'rocky']:
                cmd = f"{sudo_prefix} yum update -y"
            else:
                cmd = f"{sudo_prefix} yum update -y"  # Default to yum
            
            logger.info(f"Executing Linux update: {cmd}")
        
        # Execute update command
        result = ctx.connection.execute_command(cmd)
        
        if result.exit_code == 0:
            logger.info("Security update installation completed successfully")
        else:
            logger.error(f"Security update installation failed: {result.stderr}")
            raise RuntimeError(f"Update failed: {result.stderr}")
