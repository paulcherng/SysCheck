"""
Check engine for orchestrating compliance checks
"""
import logging
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Any, Optional


logger = logging.getLogger(__name__)


class CheckStatus(Enum):
    """Check result status"""
    NORMAL = "NORMAL"
    ABNORMAL = "ABNORMAL"
    NOT_APPLICABLE = "NOT_APPLICABLE"


@dataclass
class CheckResult:
    """Result of a compliance check"""
    check_name: str
    status: CheckStatus
    details: Dict[str, Any]
    message: str
    error: Optional[Exception] = None


class CheckEngine:
    """Orchestrates execution of all check modules"""
    
    def __init__(self, config, connection, os_probe, vm=None):
        """
        Initialize check engine
        
        Args:
            config: Config object with thresholds and policies
            connection: ConnectionAdapter instance
            os_probe: OSProbe instance
            vm: VMEntry object (optional, for context)
        """
        self.config = config
        self.connection = connection
        self.os_probe = os_probe
        self.vm = vm
        self.checks: List = []  # List of CheckModule instances
    
    def register_check(self, check) -> None:
        """
        Register a check module
        
        Args:
            check: CheckModule instance
        """
        self.checks.append(check)
        logger.debug(f"Registered check: {check.name()}")
    
    def run_all_checks(self) -> Dict[str, CheckResult]:
        """
        Execute all registered checks and return results
        
        Returns:
            Dictionary mapping check names to CheckResult objects
        """
        results = {}
        
        logger.info(f"Running {len(self.checks)} checks")
        
        for check in self.checks:
            check_name = check.name()
            logger.info(f"Executing check: {check_name}")
            
            try:
                # Create check context
                from .checks.base import CheckContext
                
                # Use provided VM or create a dummy one
                if self.vm is None:
                    from .inventory import VMEntry
                    import platform
                    
                    vm = VMEntry(
                        vm_id="local",
                        display_name="Local Machine",
                        os_type="windows" if platform.system().lower() == "windows" else "linux",
                        os_distro="unknown",
                        env_type="onprem",
                        host_or_ip="localhost",
                        port=0,
                        auth_method="local",
                        username="",
                        password_or_key="",
                        ntp_policy_group="default",
                        av_product="",
                        log_policy_group="default"
                    )
                else:
                    vm = self.vm
                
                ctx = CheckContext(
                    vm=vm,
                    config=self.config,
                    os_probe=self.os_probe,
                    connection=self.connection
                )
                
                # Execute check
                result = check.execute(ctx)
                results[check_name] = result
                
                logger.info(f"Check '{check_name}' completed with status: {result.status.value}")
                
            except Exception as e:
                logger.error(f"Check '{check_name}' failed with error: {e}")
                
                # Create NOT_APPLICABLE result for failed check
                results[check_name] = CheckResult(
                    check_name=check_name,
                    status=CheckStatus.NOT_APPLICABLE,
                    details={},
                    message=f"Check failed: {str(e)}",
                    error=e
                )
        
        logger.info(f"Completed all checks. Results: {len(results)}")
        return results
