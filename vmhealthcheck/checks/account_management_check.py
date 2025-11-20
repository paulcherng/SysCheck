"""
Account management check module
"""
import logging
from ..checkengine import CheckResult, CheckStatus
from .base import CheckModule, CheckContext


logger = logging.getLogger(__name__)


class AccountManagementCheck(CheckModule):
    """Account management compliance check"""
    
    def name(self) -> str:
        """Return check name"""
        return "account_management"
    
    def execute(self, ctx: CheckContext) -> CheckResult:
        """
        Execute account management check
        
        Args:
            ctx: CheckContext with configuration and OS probe
            
        Returns:
            CheckResult with account management status
        """
        try:
            # Get privileged accounts from OS probe
            accounts = ctx.os_probe.get_privileged_accounts()
            
            # Analyze accounts for violations
            shared_accounts = []
            accounts_without_id = []
            
            for account in accounts:
                if account.is_shared_suspected:
                    shared_accounts.append(account.account_name)
                
                # Check if account lacks unique identification
                # (This is a simplified check - in reality would need more sophisticated logic)
                if account.account_name.lower() in ['admin', 'administrator', 'sysadmin', 'root']:
                    if account.account_name not in accounts_without_id:
                        accounts_without_id.append(account.account_name)
            
            # Determine status
            has_violations = bool(shared_accounts or accounts_without_id)
            
            if not has_violations:
                status = CheckStatus.NORMAL
                message = f"Account management compliant. {len(accounts)} privileged accounts found, no violations detected."
            else:
                status = CheckStatus.ABNORMAL
                issues = []
                
                if shared_accounts:
                    issues.append(f"Shared accounts suspected: {', '.join(shared_accounts)}")
                if accounts_without_id:
                    issues.append(f"Accounts lacking unique identification: {', '.join(accounts_without_id)}")
                
                message = f"Account management non-compliant: {'; '.join(issues)}"
            
            # Format account details
            account_details = []
            for account in accounts:
                account_details.append({
                    "account_name": account.account_name,
                    "type": account.type,
                    "is_shared_suspected": account.is_shared_suspected,
                    "last_logon_time": account.last_logon.isoformat() if account.last_logon else None,
                    "password_last_set": account.password_last_set.isoformat() if account.password_last_set else None
                })
            
            return CheckResult(
                check_name=self.name(),
                status=status,
                details={
                    "privileged_accounts": account_details,
                    "total_accounts": len(accounts),
                    "shared_accounts_count": len(shared_accounts),
                    "note": "Formal approval process verification (BPM forms for account additions, removals, and transfers) requires manual review."
                },
                message=message
            )
            
        except Exception as e:
            logger.error(f"Account management check failed: {e}")
            return CheckResult(
                check_name=self.name(),
                status=CheckStatus.NOT_APPLICABLE,
                details={},
                message=f"Unable to check account management: {str(e)}",
                error=e
            )
