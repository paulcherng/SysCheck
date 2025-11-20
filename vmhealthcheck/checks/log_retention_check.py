"""
Log retention check module
"""
import logging
from ..checkengine import CheckResult, CheckStatus
from .base import CheckModule, CheckContext
from ..sudo_helper import get_sudo_prefix


logger = logging.getLogger(__name__)


class LogRetentionCheck(CheckModule):
    """Log retention compliance check"""
    
    def name(self) -> str:
        """Return check name"""
        return "log_retention"
    
    def can_remediate(self) -> bool:
        """This check supports remediation"""
        return True
    
    def execute(self, ctx: CheckContext) -> CheckResult:
        """
        Execute log retention check
        
        Args:
            ctx: CheckContext with configuration and OS probe
            
        Returns:
            CheckResult with log retention status
        """
        try:
            # Get log retention info from OS probe
            log_info = ctx.os_probe.get_log_retention()
            
            # Get threshold from configuration (180 days = 6 months)
            threshold = ctx.config.thresholds.log_retention_days
            
            # Check both system and access logs
            system_compliant = log_info.system_log_days >= threshold
            access_compliant = log_info.access_log_days >= threshold
            
            # Determine status
            if system_compliant and access_compliant:
                status = CheckStatus.NORMAL
                message = f"Log retention compliant. System: {log_info.system_log_days} days, Access: {log_info.access_log_days} days (threshold: {threshold} days)"
            else:
                status = CheckStatus.ABNORMAL
                issues = []
                if not system_compliant:
                    issues.append(f"System logs: {log_info.system_log_days} days (< {threshold})")
                if not access_compliant:
                    issues.append(f"Access logs: {log_info.access_log_days} days (< {threshold})")
                message = f"Log retention non-compliant: {'; '.join(issues)}"
            
            return CheckResult(
                check_name=self.name(),
                status=status,
                details={
                    "log_retention_days_system": log_info.system_log_days,
                    "log_retention_days_access": log_info.access_log_days,
                    "threshold": threshold
                },
                message=message
            )
            
        except Exception as e:
            logger.error(f"Log retention check failed: {e}")
            return CheckResult(
                check_name=self.name(),
                status=CheckStatus.NOT_APPLICABLE,
                details={},
                message=f"Unable to check log retention: {str(e)}",
                error=e
            )

    def remediate(self, ctx: CheckContext) -> None:
        """
        Remediate log retention configuration
        
        Args:
            ctx: CheckContext with configuration and connection
            
        Raises:
            RuntimeError: If remediation fails
        """
        try:
            threshold = ctx.config.thresholds.log_retention_days
            
            if ctx.vm.os_type == 'windows':
                self._remediate_windows(ctx, threshold)
            else:
                self._remediate_linux(ctx, threshold)
            
            logger.info("Log retention remediation completed successfully")
            
        except Exception as e:
            logger.error(f"Log retention remediation failed: {e}")
            raise RuntimeError(f"Failed to remediate log retention: {e}")
    
    def _remediate_windows(self, ctx: CheckContext, threshold_days: int) -> None:
        """Remediate Windows Event Log retention"""
        # Calculate required log size based on threshold
        # Assuming average 1KB per event and 1000 events per day for System log
        # and 5000 events per day for Security log
        system_size_mb = (threshold_days * 1000 * 1024) // (1024 * 1024)  # Convert to MB
        security_size_mb = (threshold_days * 5000 * 1024) // (1024 * 1024)
        
        # Ensure minimum size
        system_size_mb = max(system_size_mb, 100)  # At least 100MB
        security_size_mb = max(security_size_mb, 500)  # At least 500MB
        
        cmd = f"""
        # Set System log size
        $systemLog = Get-WinEvent -ListLog System
        $systemLog.MaximumSizeInBytes = {system_size_mb * 1024 * 1024}
        $systemLog.SaveChanges()
        
        # Set Security log size
        $securityLog = Get-WinEvent -ListLog Security
        $securityLog.MaximumSizeInBytes = {security_size_mb * 1024 * 1024}
        $securityLog.SaveChanges()
        
        Write-Output "Log retention updated: System={system_size_mb}MB, Security={security_size_mb}MB"
        """
        
        result = ctx.connection.execute_command(cmd)
        
        if result.exit_code != 0:
            raise RuntimeError(f"Failed to update Windows Event Log settings: {result.stderr}")
        
        logger.info(f"Windows Event Log sizes updated: System={system_size_mb}MB, Security={security_size_mb}MB")
    
    def _remediate_linux(self, ctx: CheckContext, threshold_days: int) -> None:
        """Remediate Linux log retention (rsyslog/systemd-journald)"""
        # Get sudo prefix with password if available
        sudo_prefix = get_sudo_prefix(ctx.vm.sudo_password)
        
        # For systemd-journald - create config file in /tmp first, then move
        cmd = f"""
        # Check if systemd-journald is used
        if systemctl is-active --quiet systemd-journald; then
            # Create journald configuration in /tmp
            cat > /tmp/journald-retention.conf << 'JOURNALD_EOF'
[Journal]
MaxRetentionSec={threshold_days * 24 * 3600}
SystemMaxUse=2G
JOURNALD_EOF
            
            # Move to proper location with sudo
            {sudo_prefix} mkdir -p /etc/systemd/journald.conf.d
            {sudo_prefix} mv /tmp/journald-retention.conf /etc/systemd/journald.conf.d/retention.conf
            {sudo_prefix} chmod 644 /etc/systemd/journald.conf.d/retention.conf
            {sudo_prefix} systemctl restart systemd-journald
            echo "Journald retention updated to {threshold_days} days"
        fi
        
        # For rsyslog with logrotate - create config file in /tmp first, then move
        if [ -d /etc/logrotate.d ]; then
            # Create logrotate configuration in /tmp
            cat > /tmp/rsyslog-retention << 'LOGROTATE_EOF'
/var/log/syslog
/var/log/messages
/var/log/auth.log
/var/log/secure
{{
    rotate {threshold_days // 7}
    weekly
    missingok
    notifempty
    compress
    delaycompress
    sharedscripts
    postrotate
        /usr/lib/rsyslog/rsyslog-rotate
    endscript
}}
LOGROTATE_EOF
            
            # Move to proper location with sudo
            {sudo_prefix} mv /tmp/rsyslog-retention /etc/logrotate.d/rsyslog-retention
            {sudo_prefix} chmod 644 /etc/logrotate.d/rsyslog-retention
            echo "Logrotate retention updated to {threshold_days} days"
        fi
        """
        
        result = ctx.connection.execute_command(cmd)
        
        if result.exit_code != 0:
            raise RuntimeError(f"Failed to update Linux log retention: {result.stderr}")
        
        logger.info(f"Linux log retention updated to {threshold_days} days")
