"""
CPU usage check module
"""
import logging
from ..checkengine import CheckResult, CheckStatus
from .base import CheckModule, CheckContext


logger = logging.getLogger(__name__)


class CPUCheck(CheckModule):
    """CPU usage compliance check"""
    
    def name(self) -> str:
        """Return check name"""
        return "cpu_usage"
    
    def execute(self, ctx: CheckContext) -> CheckResult:
        """
        Execute CPU usage check
        
        Args:
            ctx: CheckContext with configuration and OS probe
            
        Returns:
            CheckResult with CPU usage status
        """
        try:
            # Get CPU usage from OS probe
            cpu_usage = ctx.os_probe.get_cpu_usage()
            
            # Get threshold from configuration
            threshold = ctx.config.thresholds.cpu_usage_percent
            
            # Determine status
            if cpu_usage < threshold:
                status = CheckStatus.NORMAL
                message = f"CPU usage is {cpu_usage:.1f}% (threshold: {threshold}%)"
            else:
                status = CheckStatus.ABNORMAL
                message = f"CPU usage is {cpu_usage:.1f}% (exceeds threshold: {threshold}%)"
            
            return CheckResult(
                check_name=self.name(),
                status=status,
                details={
                    "cpu_usage_percent": cpu_usage,
                    "threshold": threshold
                },
                message=message
            )
            
        except Exception as e:
            logger.error(f"CPU check failed: {e}")
            return CheckResult(
                check_name=self.name(),
                status=CheckStatus.NOT_APPLICABLE,
                details={},
                message=f"Unable to check CPU usage: {str(e)}",
                error=e
            )
