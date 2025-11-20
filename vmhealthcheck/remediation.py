"""
Remediation manager for interactive fixes
"""
import logging
from dataclasses import dataclass
from typing import Optional


logger = logging.getLogger(__name__)


@dataclass
class RemediationAction:
    """Remediation action details"""
    description: str
    command: str
    confirmation: str


class RemediationManager:
    """Manager for interactive remediation"""
    
    def __init__(self, enabled: bool = False):
        """
        Initialize remediation manager
        
        Args:
            enabled: Whether remediation is enabled
        """
        self.enabled = enabled
    
    def prompt_and_remediate(self, check, ctx, result) -> tuple[Optional[Exception], Optional['CheckResult']]:
        """
        Prompt user and execute remediation if confirmed
        
        Args:
            check: CheckModule instance
            ctx: CheckContext
            result: CheckResult from the check
            
        Returns:
            Tuple of (Exception if remediation failed, Updated CheckResult after remediation)
        """
        if not self.enabled:
            logger.debug("Remediation is disabled")
            return None, None
        
        # Only remediate if check failed and supports remediation
        if result.status.value != "ABNORMAL":
            logger.debug(f"Check '{check.name()}' did not fail, skipping remediation")
            return None, None
        
        if not check.can_remediate():
            logger.debug(f"Check '{check.name()}' does not support remediation")
            return None, None
        
        # Prompt user
        check_name = check.name()
        message = f"\nRemediation available for '{check_name}':\n"
        message += f"Issue: {result.message}\n"
        message += f"\nDo you want to attempt automatic remediation? (yes/no): "
        
        if not self._prompt_user(message):
            logger.info(f"User declined remediation for '{check_name}'")
            return None, None
        
        # Execute remediation
        try:
            logger.info(f"Executing remediation for '{check_name}'")
            check.remediate(ctx)
            logger.info(f"Remediation completed successfully for '{check_name}'")
            
            # Re-run the check to verify remediation
            logger.info(f"Re-checking '{check_name}' after remediation...")
            updated_result = check.execute(ctx)
            
            # Add remediation info to the result
            if updated_result.details is None:
                updated_result.details = {}
            updated_result.details['remediation_attempted'] = True
            updated_result.details['remediation_successful'] = True
            updated_result.details['post_remediation_status'] = updated_result.status.value
            updated_result.details['post_remediation_message'] = updated_result.message
            
            logger.info(f"Post-remediation status for '{check_name}': {updated_result.status.value}")
            return None, updated_result
            
        except Exception as e:
            logger.error(f"Remediation failed for '{check_name}': {e}")
            
            # Add remediation failure info to the result
            if result.details is None:
                result.details = {}
            result.details['remediation_attempted'] = True
            result.details['remediation_successful'] = False
            result.details['remediation_error'] = str(e)
            
            return e, result
    
    def _prompt_user(self, message: str) -> bool:
        """
        Display prompt and get user confirmation
        
        Args:
            message: Prompt message to display
            
        Returns:
            True if user confirmed, False otherwise
        """
        try:
            response = input(message).strip().lower()
            return response in ['yes', 'y']
        except (EOFError, KeyboardInterrupt):
            logger.info("User interrupted prompt")
            return False
        except Exception as e:
            logger.error(f"Error reading user input: {e}")
            return False
