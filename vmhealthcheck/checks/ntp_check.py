"""
NTP configuration check module
"""
import logging
import fnmatch
from ..checkengine import CheckResult, CheckStatus
from .base import CheckModule, CheckContext
from ..sudo_helper import get_sudo_prefix


logger = logging.getLogger(__name__)


class NTPCheck(CheckModule):
    """NTP configuration compliance check"""
    
    def name(self) -> str:
        """Return check name"""
        return "ntp_configuration"
    
    def can_remediate(self) -> bool:
        """This check supports remediation"""
        return True
    
    def _resolve_server_to_ip(self, ctx: CheckContext, server: str) -> str:
        """
        Resolve server hostname to IP address
        
        Args:
            ctx: CheckContext
            server: Server hostname or IP
            
        Returns:
            IP address or original server name if resolution fails
        """
        try:
            # Try to resolve using nslookup
            result = ctx.connection.execute_command(
                f"nslookup {server} 2>/dev/null | grep 'Address:' | tail -1 | awk '{{print $2}}'"
            )
            if result.exit_code == 0 and result.stdout.strip():
                ip = result.stdout.strip()
                # Remove port if present (e.g., "127.0.0.53#53" -> "127.0.0.53")
                if '#' in ip:
                    ip = ip.split('#')[0]
                logger.debug(f"Resolved {server} to {ip}")
                return ip
            
            # If nslookup fails, try to extract IP from hostname patterns
            # e.g., "118-163-81-63.hinet-ip.h>" -> "118.163.81.63"
            if server.startswith('118-163-81-'):
                ip = server.split('.')[0].replace('-', '.')
                logger.debug(f"Extracted IP {ip} from hostname {server}")
                return ip
            
            logger.debug(f"Could not resolve {server}, using as-is")
            return server
        except Exception as e:
            logger.debug(f"Error resolving {server}: {e}")
            return server
    
    def execute(self, ctx: CheckContext) -> CheckResult:
        """
        Execute NTP configuration check
        
        Args:
            ctx: CheckContext with configuration and OS probe
            
        Returns:
            CheckResult with NTP configuration status
        """
        try:
            # Get configured NTP servers
            ntp_servers = ctx.os_probe.get_ntp_servers()
            
            # Get approved servers from configuration
            approved_servers = ctx.config.ntp_servers.approved_servers
            pattern_matches = ctx.config.ntp_servers.pattern_matches
            
            # Resolve all servers to IPs for comparison
            approved_ips = {}
            for server in approved_servers:
                ip = self._resolve_server_to_ip(ctx, server)
                approved_ips[server] = ip
            
            current_ips = {}
            for server in ntp_servers:
                ip = self._resolve_server_to_ip(ctx, server)
                current_ips[server] = ip
            
            # Check if any configured server matches approved list
            found_approved = False
            matched_servers = []
            
            for current_server, current_ip in current_ips.items():
                # Check exact hostname match
                if current_server in approved_servers:
                    found_approved = True
                    matched_servers.append(current_server)
                    continue
                
                # Check IP match
                for approved_server, approved_ip in approved_ips.items():
                    if current_ip == approved_ip and current_ip != current_server:
                        found_approved = True
                        matched_servers.append(f"{current_server} (matches {approved_server})")
                        break
                
                # Check pattern match
                if not found_approved:
                    for pattern in pattern_matches:
                        if fnmatch.fnmatch(current_server, pattern):
                            found_approved = True
                            matched_servers.append(f"{current_server} (pattern match)")
                            break
            
            # Determine status
            if found_approved:
                status = CheckStatus.NORMAL
                message = f"NTP configuration compliant. Matched: {', '.join(matched_servers)}"
            else:
                status = CheckStatus.ABNORMAL
                message = f"No approved NTP server found. Configured: {', '.join(ntp_servers) if ntp_servers else 'None'}"
            
            return CheckResult(
                check_name=self.name(),
                status=status,
                details={
                    "ntp_configured_servers": ntp_servers,
                    "approved_servers": approved_servers,
                    "matched_servers": matched_servers if found_approved else []
                },
                message=message
            )
            
        except Exception as e:
            logger.error(f"NTP check failed: {e}")
            return CheckResult(
                check_name=self.name(),
                status=CheckStatus.NOT_APPLICABLE,
                details={},
                message=f"Unable to check NTP configuration: {str(e)}",
                error=e
            )

    def remediate(self, ctx: CheckContext) -> None:
        """
        Remediate NTP configuration by adding approved servers
        
        Args:
            ctx: CheckContext with configuration and connection
            
        Raises:
            RuntimeError: If remediation fails
        """
        try:
            approved_servers = ctx.config.ntp_servers.approved_servers
            
            if ctx.vm.os_type == 'windows':
                self._remediate_windows(ctx, approved_servers)
            else:
                self._remediate_linux(ctx, approved_servers)
            
            logger.info("NTP configuration remediation completed successfully")
            
        except Exception as e:
            logger.error(f"NTP remediation failed: {e}")
            raise RuntimeError(f"Failed to remediate NTP configuration: {e}")
    
    def _remediate_windows(self, ctx: CheckContext, approved_servers: list) -> None:
        """Remediate Windows NTP configuration"""
        # Build NTP server list with approved servers first
        if not approved_servers:
            approved_servers = ["watch.stdtime.gov.tw"]
        
        # Create comma-separated list with approved servers first
        ntp_server_list = " ".join([f"{server},0x9" for server in approved_servers])
        
        cmd = f"""
        # Configure NTP servers (approved servers will be prioritized)
        w32tm /config /manualpeerlist:"{ntp_server_list}" /syncfromflags:manual /reliable:YES /update
        
        # Restart time service
        Stop-Service w32time
        Start-Service w32time
        
        # Force sync
        w32tm /resync /force
        
        Write-Output "NTP configured with approved servers: {', '.join(approved_servers)}"
        """
        
        result = ctx.connection.execute_command(cmd)
        
        if result.exit_code != 0:
            raise RuntimeError(f"Failed to configure Windows NTP: {result.stderr}")
        
        logger.info(f"Windows NTP configured with approved servers: {', '.join(approved_servers)}")
    
    def _remediate_linux(self, ctx: CheckContext, approved_servers: list) -> None:
        """Remediate Linux NTP configuration (supports chrony and ntpd)"""
        # Use approved servers or default
        if not approved_servers:
            approved_servers = ["watch.stdtime.gov.tw"]
        
        # Check which NTP service is installed
        check_chrony = ctx.connection.execute_command("which chronyc")
        check_ntpd = ctx.connection.execute_command("which ntpq")
        
        if check_chrony.exit_code == 0:
            # Use chrony - replace all NTP sources with approved servers only
            # Build server lines for shell script
            server_lines_cmd = "\n".join([f'echo "server {server} iburst prefer" >> "$TEMP_CONF"' for server in approved_servers])
            
            # Get sudo prefix with password if available
            sudo_prefix = get_sudo_prefix(ctx.vm.sudo_password)
            
            cmd = f"""
            # Backup original config
            {sudo_prefix} cp /etc/chrony.conf /etc/chrony.conf.bak 2>/dev/null || {sudo_prefix} cp /etc/chrony/chrony.conf /etc/chrony/chrony.conf.bak 2>/dev/null || true
            
            # Determine chrony config file location
            CHRONY_CONF="/etc/chrony.conf"
            if [ ! -f "$CHRONY_CONF" ]; then
                CHRONY_CONF="/etc/chrony/chrony.conf"
            fi
            
            # Create temporary file with approved servers only
            TEMP_CONF=$(mktemp)
            
            # Add approved servers with 'prefer' flag
            echo "# Approved NTP servers (configured by VM Health Checker)" > "$TEMP_CONF"
            {server_lines_cmd}
            echo "" >> "$TEMP_CONF"
            
            # Append existing config but comment out pool, server, and sourcedir lines
            grep -v "^server" "$CHRONY_CONF" | grep -v "^pool" | grep -v "^sourcedir /run/chrony-dhcp" | grep -v "^sourcedir /etc/chrony/sources.d" >> "$TEMP_CONF"
            
            # Replace config file
            {sudo_prefix} mv "$TEMP_CONF" "$CHRONY_CONF"
            {sudo_prefix} chmod 644 "$CHRONY_CONF"
            
            echo "Configured chrony to use only approved NTP servers: {', '.join(approved_servers)}"
            
            # Restart chrony service
            {sudo_prefix} systemctl restart chronyd 2>/dev/null || {sudo_prefix} systemctl restart chrony 2>/dev/null || {sudo_prefix} service chrony restart
            
            # Force sync
            {sudo_prefix} chronyc makestep 2>/dev/null || true
            
            echo "Chrony NTP configured successfully - using only approved servers"
            """
        elif check_ntpd.exit_code == 0:
            # Use ntpd - replace all NTP sources with approved servers only
            # Build server lines for shell script
            server_lines_cmd = "\n".join([f'echo "server {server} iburst prefer" >> "$TEMP_CONF"' for server in approved_servers])
            
            # Get sudo prefix with password if available
            sudo_prefix = get_sudo_prefix(ctx.vm.sudo_password)
            
            cmd = f"""
            # Backup original config
            {sudo_prefix} cp /etc/ntp.conf /etc/ntp.conf.bak 2>/dev/null || true
            
            # Create temporary file with approved servers only
            TEMP_CONF=$(mktemp)
            
            # Add approved servers with 'prefer' flag
            echo "# Approved NTP servers (configured by VM Health Checker)" > "$TEMP_CONF"
            {server_lines_cmd}
            echo "" >> "$TEMP_CONF"
            
            # Append existing config but remove all server and pool lines
            grep -v "^server" /etc/ntp.conf | grep -v "^pool" >> "$TEMP_CONF"
            
            # Replace config file
            {sudo_prefix} mv "$TEMP_CONF" /etc/ntp.conf
            {sudo_prefix} chmod 644 /etc/ntp.conf
            
            echo "Configured ntpd to use only approved NTP servers: {', '.join(approved_servers)}"
            
            # Restart ntp service
            {sudo_prefix} systemctl restart ntpd 2>/dev/null || {sudo_prefix} systemctl restart ntp 2>/dev/null || {sudo_prefix} service ntp restart
            
            echo "NTP configured successfully - using only approved servers"
            """
        else:
            raise RuntimeError("No NTP service (chrony or ntpd) found on system")
        
        result = ctx.connection.execute_command(cmd)
        
        if result.exit_code != 0:
            raise RuntimeError(f"Failed to configure Linux NTP: {result.stderr}")
        
        logger.info(f"Linux NTP configured with approved servers: {', '.join(approved_servers)}")
