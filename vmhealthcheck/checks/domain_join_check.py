"""
Domain join check module
"""
import logging
from ..checkengine import CheckResult, CheckStatus
from .base import CheckModule, CheckContext
from ..sudo_helper import get_sudo_prefix


logger = logging.getLogger(__name__)


class DomainJoinCheck(CheckModule):
    """Domain membership compliance check"""
    
    def name(self) -> str:
        """Return check name"""
        return "domain_membership"
    
    def can_remediate(self) -> bool:
        """This check supports remediation"""
        return True
    
    def execute(self, ctx: CheckContext) -> CheckResult:
        """
        Execute domain membership check
        
        Args:
            ctx: CheckContext with configuration and OS probe
            
        Returns:
            CheckResult with domain membership status
        """
        try:
            # Skip check for cloud VMs (AWS, Azure)
            if ctx.vm.env_type in ['aws', 'azure']:
                return CheckResult(
                    check_name=self.name(),
                    status=CheckStatus.NOT_APPLICABLE,
                    details={
                        "reason": "Cloud VM - domain join not required"
                    },
                    message="Domain membership check not applicable for cloud VMs"
                )
            
            # Check if machine is joined to iead.local domain
            is_domain_member = self._check_domain_membership(ctx)
            
            if is_domain_member:
                return CheckResult(
                    check_name=self.name(),
                    status=CheckStatus.NORMAL,
                    details={
                        "domain_member": True,
                        "domain": "iead.local"
                    },
                    message="Machine is joined to iead.local domain"
                )
            else:
                return CheckResult(
                    check_name=self.name(),
                    status=CheckStatus.ABNORMAL,
                    details={
                        "domain_member": False,
                        "recommendation": "Join machine to iead.local domain for centralized management"
                    },
                    message="Machine is not joined to iead.local domain"
                )
            
        except Exception as e:
            logger.error(f"Domain membership check failed: {e}")
            return CheckResult(
                check_name=self.name(),
                status=CheckStatus.NOT_APPLICABLE,
                details={},
                message=f"Unable to check domain membership: {str(e)}",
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
    
    def remediate(self, ctx: CheckContext) -> None:
        """
        Remediate domain membership by joining iead.local domain
        
        Args:
            ctx: CheckContext with configuration and connection
            
        Raises:
            RuntimeError: If remediation fails
        """
        try:
            if ctx.vm.os_type == 'windows':
                self._remediate_windows(ctx)
            else:
                self._remediate_linux(ctx)
            
            logger.info("Domain join remediation completed successfully")
            
        except Exception as e:
            logger.error(f"Domain join remediation failed: {e}")
            raise RuntimeError(f"Failed to join domain: {e}")
    
    def _remediate_windows(self, ctx: CheckContext) -> None:
        """Join Windows machine to iead.local domain"""
        print("\n" + "="*60)
        print("Windows Domain Join Configuration")
        print("="*60)
        print("\nTo join this Windows machine to iead.local domain, you need:")
        print("1. Domain administrator credentials")
        print("2. Network connectivity to domain controller")
        print()
        
        domain_user = input("Enter domain administrator username (e.g., IEAD\\admin): ").strip()
        if not domain_user:
            raise RuntimeError("Domain username is required")
        
        domain_password = input("Enter domain administrator password: ").strip()
        if not domain_password:
            raise RuntimeError("Domain password is required")
        
        print("\nJoining domain...")
        
        cmd = f"""
        $domain = "iead.local"
        $username = "{domain_user}"
        $password = ConvertTo-SecureString "{domain_password}" -AsPlainText -Force
        $credential = New-Object System.Management.Automation.PSCredential($username, $password)
        
        try {{
            Add-Computer -DomainName $domain -Credential $credential -Force -ErrorAction Stop
            Write-Output "SUCCESS: Machine joined to iead.local domain"
            Write-Output "REBOOT REQUIRED: Please restart the machine to complete domain join"
        }} catch {{
            Write-Error $_.Exception.Message
            exit 1
        }}
        """
        
        result = ctx.connection.execute_command(cmd)
        
        if result.exit_code != 0:
            raise RuntimeError(f"Failed to join Windows domain: {result.stderr}")
        
        print("\n" + result.stdout)
        logger.info("Windows machine joined to iead.local domain")
    
    def _remediate_linux(self, ctx: CheckContext) -> None:
        """Join Linux machine to iead.local domain"""
        print("\n" + "="*60)
        print("Linux Domain Join Configuration")
        print("="*60)
        print("\nTo join this Linux machine to iead.local domain, you need:")
        print("1. Domain administrator credentials")
        print("2. Network connectivity to domain controller")
        print("3. Required packages: realmd, sssd, adcli")
        print()
        
        domain_user = input("Enter domain administrator username (e.g., admin): ").strip()
        if not domain_user:
            raise RuntimeError("Domain username is required")
        
        domain_password = input("Enter domain administrator password: ").strip()
        if not domain_password:
            raise RuntimeError("Domain password is required")
        
        print("\nInstalling required packages and joining domain...")
        
        # Get sudo prefix with password if available
        sudo_prefix = get_sudo_prefix(ctx.vm.sudo_password)
        
        cmd = f"""
        # Install required packages
        if command -v apt-get >/dev/null 2>&1; then
            {sudo_prefix} apt-get update
            {sudo_prefix} apt-get install -y realmd sssd sssd-tools adcli krb5-user packagekit samba-common-bin
        elif command -v yum >/dev/null 2>&1; then
            {sudo_prefix} yum install -y realmd sssd adcli krb5-workstation samba-common-tools
        else
            echo "ERROR: Unsupported package manager"
            exit 1
        fi
        
        # Discover domain
        {sudo_prefix} realm discover iead.local
        
        # Join domain
        echo "{domain_password}" | {sudo_prefix} realm join --user={domain_user} iead.local
        
        if [ $? -eq 0 ]; then
            echo "SUCCESS: Machine joined to iead.local domain"
            
            # Configure SSSD for home directory creation
            {sudo_prefix} sed -i '/\\[domain\\/iead.local\\]/a use_fully_qualified_names = False' /etc/sssd/sssd.conf
            {sudo_prefix} sed -i '/\\[domain\\/iead.local\\]/a fallback_homedir = /home/%u' /etc/sssd/sssd.conf
            
            # Restart SSSD
            {sudo_prefix} systemctl restart sssd
            
            echo "Domain join completed successfully"
        else
            echo "ERROR: Failed to join domain"
            exit 1
        fi
        """
        
        result = ctx.connection.execute_command(cmd)
        
        if result.exit_code != 0:
            raise RuntimeError(f"Failed to join Linux domain: {result.stderr}")
        
        print("\n" + result.stdout)
        logger.info("Linux machine joined to iead.local domain")
