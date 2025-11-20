"""
Disk usage check module
"""
import logging
from ..checkengine import CheckResult, CheckStatus
from .base import CheckModule, CheckContext


logger = logging.getLogger(__name__)


class DiskCheck(CheckModule):
    """Disk usage compliance check"""
    
    def name(self) -> str:
        """Return check name"""
        return "storage_capacity"
    
    def execute(self, ctx: CheckContext) -> CheckResult:
        """
        Execute disk usage check
        
        Args:
            ctx: CheckContext with configuration and OS probe
            
        Returns:
            CheckResult with disk usage status
        """
        try:
            # Get disk usage from OS probe
            partitions = ctx.os_probe.get_disk_usage()
            
            # Get threshold from configuration
            threshold = ctx.config.thresholds.disk_usage_percent
            
            # Check each partition
            abnormal_partitions = []
            partition_details = []
            
            for partition in partitions:
                partition_status = "NORMAL" if partition.usage_percent < threshold else "ABNORMAL"
                
                partition_details.append({
                    "mount_or_drive": partition.mount_or_drive,
                    "usage_percent": partition.usage_percent,
                    "status": partition_status
                })
                
                if partition.usage_percent >= threshold:
                    abnormal_partitions.append(
                        f"{partition.mount_or_drive} ({partition.usage_percent:.1f}%)"
                    )
            
            # Determine overall status
            if abnormal_partitions:
                status = CheckStatus.ABNORMAL
                message = f"Disk usage exceeds threshold on: {', '.join(abnormal_partitions)}"
            else:
                status = CheckStatus.NORMAL
                message = f"All disk partitions are below {threshold}% usage"
            
            return CheckResult(
                check_name=self.name(),
                status=status,
                details={
                    "disk_partitions": partition_details,
                    "threshold": threshold
                },
                message=message
            )
            
        except Exception as e:
            logger.error(f"Disk check failed: {e}")
            return CheckResult(
                check_name=self.name(),
                status=CheckStatus.NOT_APPLICABLE,
                details={},
                message=f"Unable to check disk usage: {str(e)}",
                error=e
            )
