"""
Password policy check module
"""
import logging
from ..checkengine import CheckResult, CheckStatus
from .base import CheckModule, CheckContext


logger = logging.getLogger(__name__)


class PasswordPolicyCheck(CheckModule):
    """Password policy compliance check"""
    
    def name(self) -> str:
        """Return check name"""
        return "password_policy"
    
    def execute(self, ctx: CheckContext) -> CheckResult:
        """
        Execute password policy check
        
        Args:
            ctx: CheckContext with configuration and OS probe
            
        Returns:
            CheckResult with password policy status
        """
        try:
            # Check if machine is domain-joined to iead.local
            is_domain_member = self._check_domain_membership(ctx)
            
            if is_domain_member:
                # Domain-joined machines are considered compliant
                # as they inherit domain password policy
                return CheckResult(
                    check_name=self.name(),
                    status=CheckStatus.NORMAL,
                    details={
                        "domain_member": True,
                        "domain": "iead.local",
                        "note": "Machine is domain-joined. Password policy is managed by domain controller."
                    },
                    message="Password policy compliant (domain-joined to iead.local)"
                )
            
            # Get password policy from OS probe
            policy_info = ctx.os_probe.get_password_policy()
            
            # Get requirements from configuration
            priv_min_length = ctx.config.password_policy.privileged_min_length
            high_min_length = ctx.config.password_policy.high_privilege_min_length
            max_age = ctx.config.password_policy.max_password_age_days
            complexity_required = ctx.config.password_policy.complexity_classes_required
            
            # Check privileged account policy
            priv_length_ok = policy_info.privileged_policy.min_length >= priv_min_length
            priv_age_ok = policy_info.privileged_policy.max_age_days <= max_age
            priv_complexity_ok = policy_info.privileged_policy.complexity_classes >= complexity_required
            
            # Check high-privilege account policy
            high_length_ok = policy_info.high_priv_policy.min_length >= high_min_length
            high_age_ok = policy_info.high_priv_policy.max_age_days <= max_age
            high_complexity_ok = policy_info.high_priv_policy.complexity_classes >= complexity_required
            
            # Determine overall status
            all_compliant = (priv_length_ok and priv_age_ok and priv_complexity_ok and
                           high_length_ok and high_age_ok and high_complexity_ok)
            
            if all_compliant:
                status = CheckStatus.NORMAL
                message = "Password policy compliant for all account types"
            else:
                status = CheckStatus.ABNORMAL
                issues = []
                
                if not priv_length_ok:
                    issues.append(f"Privileged min length: {policy_info.privileged_policy.min_length} (required: {priv_min_length})")
                if not priv_age_ok:
                    issues.append(f"Privileged max age: {policy_info.privileged_policy.max_age_days} days (required: ≤{max_age})")
                if not priv_complexity_ok:
                    issues.append(f"Privileged complexity: {policy_info.privileged_policy.complexity_classes}/4 classes (required: {complexity_required})")
                
                if not high_length_ok:
                    issues.append(f"High-privilege min length: {policy_info.high_priv_policy.min_length} (required: {high_min_length})")
                if not high_age_ok:
                    issues.append(f"High-privilege max age: {policy_info.high_priv_policy.max_age_days} days (required: ≤{max_age})")
                if not high_complexity_ok:
                    issues.append(f"High-privilege complexity: {policy_info.high_priv_policy.complexity_classes}/4 classes (required: {complexity_required})")
                
                message = f"Password policy non-compliant: {'; '.join(issues)}"
            
            # Generate remediation guidance
            remediation_guidance = self._generate_remediation_guidance(
                ctx.vm.os_type,
                policy_info,
                priv_min_length,
                high_min_length,
                max_age,
                complexity_required
            )
            
            return CheckResult(
                check_name=self.name(),
                status=status,
                details={
                    "password_policy_privileged": {
                        "min_length": policy_info.privileged_policy.min_length,
                        "max_age_days": policy_info.privileged_policy.max_age_days,
                        "complexity_enabled": policy_info.privileged_policy.complexity_enabled,
                        "complexity_classes_required": policy_info.privileged_policy.complexity_classes
                    },
                    "password_policy_high_privileged": {
                        "min_length": policy_info.high_priv_policy.min_length,
                        "max_age_days": policy_info.high_priv_policy.max_age_days,
                        "complexity_enabled": policy_info.high_priv_policy.complexity_enabled,
                        "complexity_classes_required": policy_info.high_priv_policy.complexity_classes
                    },
                    "remediation_guidance": remediation_guidance
                },
                message=message
            )
            
        except Exception as e:
            logger.error(f"Password policy check failed: {e}")
            return CheckResult(
                check_name=self.name(),
                status=CheckStatus.NOT_APPLICABLE,
                details={},
                message=f"Unable to check password policy: {str(e)}",
                error=e
            )
    
    def _check_domain_membership(self, ctx: CheckContext) -> bool:
        """
        Check if machine is joined to iead.local domain
        
        Args:
            ctx: CheckContext with connection
            
        Returns:
            True if machine is domain member, False otherwise
        """
        try:
            if ctx.vm.os_type == 'windows':
                # Check Windows domain membership
                cmd = """
                $cs = Get-CimInstance Win32_ComputerSystem
                if ($cs.PartOfDomain) {
                    Write-Output $cs.Domain
                } else {
                    Write-Output "WORKGROUP"
                }
                """
                result = ctx.connection.execute_command(cmd)
                
                if result.exit_code == 0:
                    domain = result.stdout.strip().lower()
                    logger.debug(f"Windows domain: {domain}")
                    return 'iead.local' in domain
            else:
                # Check Linux domain membership (realm/sssd)
                cmd = """
                # Check realm
                if command -v realm >/dev/null 2>&1; then
                    realm list 2>/dev/null | grep -i 'domain-name:' | awk '{print $2}'
                fi
                
                # Check sssd
                if [ -f /etc/sssd/sssd.conf ]; then
                    grep -i 'domains' /etc/sssd/sssd.conf | head -1 | cut -d'=' -f2 | tr -d ' '
                fi
                
                # Check Samba/Winbind
                if command -v net >/dev/null 2>&1; then
                    net ads info 2>/dev/null | grep -i 'Realm:' | awk '{print $2}'
                fi
                """
                result = ctx.connection.execute_command(cmd)
                
                if result.exit_code == 0 and result.stdout.strip():
                    domain = result.stdout.strip().lower()
                    logger.debug(f"Linux domain: {domain}")
                    return 'iead.local' in domain
            
            return False
            
        except Exception as e:
            logger.warning(f"Failed to check domain membership: {e}")
            return False
    
    def _generate_remediation_guidance(self, os_type, policy_info, priv_min, high_min, max_age, complexity):
        """Generate OS-specific remediation guidance"""
        
        guidance = []
        
        if os_type == 'windows':
            guidance.append("Windows Password Policy Remediation:")
            guidance.append("")
            guidance.append("For Domain Password Policy:")
            guidance.append("1. Open 'Group Policy Management' (gpmc.msc)")
            guidance.append("2. Navigate to: Default Domain Policy > Computer Configuration > Policies > Windows Settings > Security Settings > Account Policies > Password Policy")
            guidance.append(f"3. Set 'Minimum password length' to {priv_min} characters")
            guidance.append(f"4. Set 'Maximum password age' to {max_age} days")
            guidance.append("5. Enable 'Password must meet complexity requirements'")
            guidance.append("")
            guidance.append("For Local Security Policy:")
            guidance.append("1. Open 'Local Security Policy' (secpol.msc)")
            guidance.append("2. Navigate to: Security Settings > Account Policies > Password Policy")
            guidance.append(f"3. Set 'Minimum password length' to {priv_min} characters")
            guidance.append(f"4. Set 'Maximum password age' to {max_age} days")
            guidance.append("5. Enable 'Password must meet complexity requirements'")
        else:
            guidance.append("Linux Password Policy Remediation:")
            guidance.append("")
            guidance.append("Edit /etc/login.defs:")
            guidance.append(f"  PASS_MAX_DAYS {max_age}")
            guidance.append(f"  PASS_MIN_LEN {priv_min}")
            guidance.append("")
            guidance.append("Edit /etc/pam.d/system-auth and /etc/pam.d/password-auth:")
            guidance.append("  Add or modify the pam_pwquality line:")
            guidance.append(f"  password requisite pam_pwquality.so retry=3 minlen={priv_min} dcredit=-1 ucredit=-1 ocredit=-1 lcredit=-1")
            guidance.append("")
            guidance.append("For existing users, update password age:")
            guidance.append(f"  chage -M {max_age} <username>")
        
        return "\n".join(guidance)
