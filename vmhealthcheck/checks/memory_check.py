"""
Memory usage check module
"""
import logging
from ..checkengine import CheckResult, CheckStatus
from .base import CheckModule, CheckContext


logger = logging.getLogger(__name__)


class MemoryCheck(CheckModule):
    """Memory usage compliance check"""
    
    def name(self) -> str:
        """Return check name"""
        return "memory_usage"
    
    def execute(self, ctx: CheckContext) -> CheckResult:
        """
        Execute memory usage check
        
        Args:
            ctx: CheckContext with configuration and OS probe
            
        Returns:
            CheckResult with memory usage status
        """
        try:
            # Get memory usage from OS probe
            memory_usage = ctx.os_probe.get_memory_usage()
            
            # Get threshold from configuration
            threshold = ctx.config.thresholds.memory_usage_percent
            
            # Determine status
            if memory_usage < threshold:
                status = CheckStatus.NORMAL
                message = f"Memory usage is {memory_usage:.1f}% (threshold: {threshold}%)"
            else:
                status = CheckStatus.ABNORMAL
                message = f"Memory usage is {memory_usage:.1f}% (exceeds threshold: {threshold}%)"
            
            return CheckResult(
                check_name=self.name(),
                status=status,
                details={
                    "memory_usage_percent": memory_usage,
                    "threshold": threshold
                },
                message=message
            )
            
        except Exception as e:
            logger.error(f"Memory check failed: {e}")
            return CheckResult(
                check_name=self.name(),
                status=CheckStatus.NOT_APPLICABLE,
                details={},
                message=f"Unable to check memory usage: {str(e)}",
                error=e
            )
