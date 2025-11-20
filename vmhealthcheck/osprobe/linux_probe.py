"""
Linux OS probe implementation
"""
import logging
import re
from datetime import datetime, timedelta
from typing import List
from .base import (
    OSProbe, DiskPartition, AVInfo, LogRetentionInfo,
    PasswordPolicy, PasswordPolicyInfo, AccountInfo
)


logger = logging.getLogger(__name__)


class LinuxProbe(OSProbe):
    """Linux OS probe implementation"""
    
    def __init__(self, connection):
        """
        Initialize Linux probe
        
        Args:
            connection: ConnectionAdapter instance
        """
        super().__init__(connection)
        self.sudo_password = None
    
    def set_sudo_password(self, password: str) -> None:
        """
        Set sudo password for privileged operations
        
        Args:
            password: Sudo password
        """
        self.sudo_password = password
    
    def execute_sudo_command(self, cmd: str) -> 'CommandResult':
        """
        Execute command with sudo using stored password
        
        Args:
            cmd: Command to execute (without sudo prefix)
            
        Returns:
            CommandResult from command execution
        """
        if self.sudo_password:
            # Use echo to pipe password to sudo -S
            full_cmd = f"echo '{self.sudo_password}' | sudo -S {cmd}"
        else:
            # Fall back to regular sudo (will prompt if needed)
            full_cmd = f"sudo {cmd}"
        
        return self.connection.execute_command(full_cmd)
    
    def get_cpu_usage(self) -> float:
        """Get CPU usage percentage"""
        try:
            # Use top command to get CPU usage
            result = self.connection.execute_command(
                "top -bn1 | grep 'Cpu(s)' | awk '{print $2}' | cut -d'%' -f1"
            )
            
            if result.exit_code == 0 and result.stdout.strip():
                cpu_usage = float(result.stdout.strip())
                logger.debug(f"CPU usage: {cpu_usage}%")
                return cpu_usage
            
            # Fallback: parse /proc/stat
            result = self.connection.execute_command(
                "cat /proc/stat | grep '^cpu ' | awk '{usage=($2+$4)*100/($2+$4+$5)} END {print usage}'"
            )
            
            if result.exit_code == 0 and result.stdout.strip():
                cpu_usage = float(result.stdout.strip())
                logger.debug(f"CPU usage (from /proc/stat): {cpu_usage}%")
                return cpu_usage
            
            raise RuntimeError("Unable to retrieve CPU usage")
            
        except Exception as e:
            logger.error(f"Failed to get CPU usage: {e}")
            raise RuntimeError(f"Failed to get CPU usage: {e}")
    
    def get_memory_usage(self) -> float:
        """Get memory usage percentage"""
        try:
            # Use free command
            result = self.connection.execute_command(
                "free | grep Mem | awk '{print ($3/$2) * 100.0}'"
            )
            
            if result.exit_code == 0 and result.stdout.strip():
                mem_usage = float(result.stdout.strip())
                logger.debug(f"Memory usage: {mem_usage}%")
                return mem_usage
            
            raise RuntimeError("Unable to retrieve memory usage")
            
        except Exception as e:
            logger.error(f"Failed to get memory usage: {e}")
            raise RuntimeError(f"Failed to get memory usage: {e}")
    
    def get_disk_usage(self) -> List[DiskPartition]:
        """Get disk usage for all partitions"""
        try:
            # Use df command
            result = self.connection.execute_command(
                "df -h | grep -E '^/dev/' | awk '{print $6,$5}'"
            )
            
            if result.exit_code != 0:
                raise RuntimeError("df command failed")
            
            partitions = []
            for line in result.stdout.strip().split('\n'):
                if not line.strip():
                    continue
                
                parts = line.split()
                if len(parts) >= 2:
                    mount_point = parts[0]
                    usage_str = parts[1].rstrip('%')
                    
                    try:
                        usage_percent = float(usage_str)
                        partitions.append(DiskPartition(
                            mount_or_drive=mount_point,
                            usage_percent=usage_percent
                        ))
                    except ValueError:
                        continue
            
            logger.debug(f"Found {len(partitions)} disk partitions")
            return partitions
            
        except Exception as e:
            logger.error(f"Failed to get disk usage: {e}")
            raise RuntimeError(f"Failed to get disk usage: {e}")
    
    def get_ntp_servers(self) -> List[str]:
        """Get configured NTP servers"""
        try:
            servers = []
            
            # Try chrony first
            result = self.connection.execute_command("which chronyc")
            if result.exit_code == 0:
                result = self.connection.execute_command(
                    "chronyc sources | grep '^\\^' | awk '{print $2}'"
                )
                if result.exit_code == 0:
                    for line in result.stdout.strip().split('\n'):
                        server = line.strip()
                        if server:
                            servers.append(server)
                
                # Also check config file
                result = self.connection.execute_command(
                    "grep -E '^(server|pool)' /etc/chrony.conf 2>/dev/null | awk '{print $2}'"
                )
                if result.exit_code == 0:
                    for line in result.stdout.strip().split('\n'):
                        server = line.strip()
                        if server and server not in servers:
                            servers.append(server)
            
            # Try ntpd if chrony not found
            if not servers:
                result = self.connection.execute_command("which ntpq")
                if result.exit_code == 0:
                    result = self.connection.execute_command(
                        "ntpq -p | grep '^\\*\\|^+' | awk '{print $1}' | sed 's/^[*+]//'"
                    )
                    if result.exit_code == 0:
                        for line in result.stdout.strip().split('\n'):
                            server = line.strip()
                            if server:
                                servers.append(server)
                    
                    # Also check config file
                    result = self.connection.execute_command(
                        "grep -E '^server' /etc/ntp.conf 2>/dev/null | awk '{print $2}'"
                    )
                    if result.exit_code == 0:
                        for line in result.stdout.strip().split('\n'):
                            server = line.strip()
                            if server and server not in servers:
                                servers.append(server)
            
            logger.debug(f"Found NTP servers: {servers}")
            return servers
            
        except Exception as e:
            logger.error(f"Failed to get NTP servers: {e}")
            raise RuntimeError(f"Failed to get NTP servers: {e}")

    def get_av_info(self) -> AVInfo:
        """Get antivirus information"""
        try:
            # Try ClamAV
            result = self.connection.execute_command("which clamscan")
            if result.exit_code == 0:
                return self._get_clamav_info()
            
            # Try ESET - check for efs.service or esets daemon
            result = self.connection.execute_command("systemctl is-active efs.service 2>/dev/null")
            if result.exit_code == 0 and 'active' in result.stdout.lower():
                return self._get_eset_linux_info()
            
            # Also check for traditional ESET daemon
            result = self.connection.execute_command("which /opt/eset/esets/sbin/esets_daemon")
            if result.exit_code == 0:
                return self._get_eset_linux_info()
            
            # No antivirus found
            raise RuntimeError("No supported antivirus found")
            
        except Exception as e:
            logger.error(f"Failed to get antivirus info: {e}")
            raise RuntimeError(f"Failed to get antivirus info: {e}")
    
    def _get_clamav_info(self) -> AVInfo:
        """Get ClamAV information"""
        try:
            # Get definition update date from freshclam log
            result = self.connection.execute_command(
                "grep 'Database updated' /var/log/clamav/freshclam.log 2>/dev/null | tail -1 | awk '{print $1, $2}'"
            )
            
            def_update_date = datetime.now() - timedelta(days=999)
            if result.exit_code == 0 and result.stdout.strip():
                try:
                    def_update_date = datetime.strptime(result.stdout.strip(), "%a %b %d %H:%M:%S %Y")
                except:
                    pass
            
            # Get last scan date from clamav log
            result = self.connection.execute_command(
                "grep 'SCAN SUMMARY' /var/log/clamav/clamav.log 2>/dev/null | tail -1 | awk '{print $1, $2}'"
            )
            
            last_scan_date = datetime.now() - timedelta(days=999)
            if result.exit_code == 0 and result.stdout.strip():
                try:
                    last_scan_date = datetime.strptime(result.stdout.strip(), "%a %b %d %H:%M:%S %Y")
                except:
                    pass
            
            return AVInfo(
                product="ClamAV",
                def_update_date=def_update_date,
                last_full_scan_date=last_scan_date
            )
            
        except Exception as e:
            logger.error(f"Failed to get ClamAV info: {e}")
            raise
    
    def _get_eset_linux_info(self) -> AVInfo:
        """Get ESET antivirus information for Linux"""
        try:
            def_update_date = datetime.now() - timedelta(days=999)
            last_scan_date = datetime.now() - timedelta(days=999)
            
            # Try efs.service status first (newer ESET versions)
            result = self.connection.execute_command(
                "systemctl status efs.service 2>/dev/null | grep -i 'virus database\\|signature'"
            )
            
            if result.exit_code == 0 and result.stdout.strip():
                # Try to extract date from status
                match = re.search(r'(\d{4}-\d{2}-\d{2})', result.stdout)
                if match:
                    try:
                        def_update_date = datetime.strptime(match.group(1), "%Y-%m-%d")
                    except:
                        pass
            
            # Try traditional esets_ctl command
            if def_update_date.year < 2020:  # If we didn't get a good date
                result = self.connection.execute_command(
                    "/opt/eset/esets/bin/esets_ctl status 2>/dev/null"
                )
                
                if result.exit_code == 0:
                    # Parse ESET status output
                    for line in result.stdout.split('\n'):
                        if 'Virus signature database' in line or 'Last update' in line:
                            # Try to extract date
                            match = re.search(r'(\d{4}-\d{2}-\d{2})', line)
                            if match:
                                try:
                                    def_update_date = datetime.strptime(match.group(1), "%Y-%m-%d")
                                except:
                                    pass
            
            # Check ESET logs for recent activity
            result = self.connection.execute_command(
                "journalctl -u efs.service --since '7 days ago' 2>/dev/null | grep -i 'update\\|scan' | tail -5"
            )
            
            if result.exit_code == 0 and result.stdout.strip():
                # If we see recent activity, use a more recent date
                def_update_date = datetime.now() - timedelta(days=1)
            
            return AVInfo(
                product="ESET",
                def_update_date=def_update_date,
                last_full_scan_date=last_scan_date
            )
            
        except Exception as e:
            logger.error(f"Failed to get ESET info: {e}")
            raise
    
    def get_log_retention(self) -> LogRetentionInfo:
        """Get log retention configuration"""
        try:
            system_log_days = 180
            access_log_days = 180
            
            # Check logrotate configuration
            result = self.connection.execute_command(
                "grep -r 'rotate' /etc/logrotate.d/ /etc/logrotate.conf 2>/dev/null | grep -E 'syslog|messages' | head -1"
            )
            
            if result.exit_code == 0 and result.stdout.strip():
                # Parse rotation count
                match = re.search(r'rotate\s+(\d+)', result.stdout)
                if match:
                    rotate_count = int(match.group(1))
                    # Assume weekly rotation by default
                    system_log_days = rotate_count * 7
            
            # Check for auth log rotation
            result = self.connection.execute_command(
                "grep -r 'rotate' /etc/logrotate.d/ /etc/logrotate.conf 2>/dev/null | grep -E 'auth|secure' | head -1"
            )
            
            if result.exit_code == 0 and result.stdout.strip():
                match = re.search(r'rotate\s+(\d+)', result.stdout)
                if match:
                    rotate_count = int(match.group(1))
                    access_log_days = rotate_count * 7
            
            logger.debug(f"Log retention - System: {system_log_days} days, Access: {access_log_days} days")
            
            return LogRetentionInfo(
                system_log_days=system_log_days,
                access_log_days=access_log_days
            )
            
        except Exception as e:
            logger.error(f"Failed to get log retention: {e}")
            raise RuntimeError(f"Failed to get log retention: {e}")
    
    def get_last_security_update(self) -> datetime:
        """Get date of last security update"""
        try:
            # Try yum/dnf (RedHat-based)
            result = self.connection.execute_command("which yum")
            if result.exit_code == 0:
                result = self.connection.execute_command(
                    "yum history 2>/dev/null | grep -E 'Update|Install' | head -1 | awk '{print $5, $6}'"
                )
                if result.exit_code == 0 and result.stdout.strip():
                    try:
                        date_str = result.stdout.strip()
                        update_date = datetime.strptime(date_str, "%Y-%m-%d %H:%M")
                        logger.debug(f"Last security update (yum): {update_date}")
                        return update_date
                    except:
                        pass
            
            # Try dnf
            result = self.connection.execute_command("which dnf")
            if result.exit_code == 0:
                result = self.connection.execute_command(
                    "dnf history 2>/dev/null | grep -E 'upgrade|update' | head -1 | awk '{print $5, $6}'"
                )
                if result.exit_code == 0 and result.stdout.strip():
                    try:
                        date_str = result.stdout.strip()
                        update_date = datetime.strptime(date_str, "%Y-%m-%d %H:%M")
                        logger.debug(f"Last security update (dnf): {update_date}")
                        return update_date
                    except:
                        pass
            
            # Try apt (Debian/Ubuntu)
            result = self.connection.execute_command("which apt")
            if result.exit_code == 0:
                result = self.connection.execute_command(
                    "grep 'upgrade' /var/log/apt/history.log 2>/dev/null | tail -1 | grep -oP 'Start-Date: \\K[^\\n]+'"
                )
                if result.exit_code == 0 and result.stdout.strip():
                    try:
                        date_str = result.stdout.strip()
                        update_date = datetime.strptime(date_str, "%Y-%m-%d  %H:%M:%S")
                        logger.debug(f"Last security update (apt): {update_date}")
                        return update_date
                    except:
                        pass
            
            # Fallback: return very old date
            logger.warning("Unable to determine last security update date")
            return datetime.now() - timedelta(days=999)
            
        except Exception as e:
            logger.error(f"Failed to get last security update: {e}")
            raise RuntimeError(f"Failed to get last security update: {e}")
    
    def get_password_policy(self) -> PasswordPolicyInfo:
        """Get password policy configuration"""
        try:
            # Parse /etc/login.defs
            result = self.connection.execute_command(
                "grep -E '^PASS_MAX_DAYS|^PASS_MIN_LEN' /etc/login.defs 2>/dev/null"
            )
            
            max_age_days = 90
            min_length = 8
            
            if result.exit_code == 0:
                for line in result.stdout.split('\n'):
                    if 'PASS_MAX_DAYS' in line:
                        match = re.search(r'PASS_MAX_DAYS\s+(\d+)', line)
                        if match:
                            max_age_days = int(match.group(1))
                    elif 'PASS_MIN_LEN' in line:
                        match = re.search(r'PASS_MIN_LEN\s+(\d+)', line)
                        if match:
                            min_length = int(match.group(1))
            
            # Check PAM for complexity
            result = self.connection.execute_command(
                "grep -E 'pam_pwquality|pam_cracklib' /etc/pam.d/system-auth /etc/pam.d/password-auth 2>/dev/null | head -1"
            )
            
            complexity_enabled = result.exit_code == 0 and result.stdout.strip() != ""
            complexity_classes = 3 if complexity_enabled else 0
            
            # Assume same policy for both privileged and high-privilege accounts
            policy = PasswordPolicy(
                min_length=min_length,
                max_age_days=max_age_days,
                complexity_enabled=complexity_enabled,
                complexity_classes=complexity_classes
            )
            
            return PasswordPolicyInfo(
                privileged_policy=policy,
                high_priv_policy=policy
            )
            
        except Exception as e:
            logger.error(f"Failed to get password policy: {e}")
            raise RuntimeError(f"Failed to get password policy: {e}")
    
    def get_privileged_accounts(self) -> List[AccountInfo]:
        """Get list of privileged accounts"""
        try:
            accounts = []
            
            # Get UID 0 accounts (root and equivalents)
            result = self.connection.execute_command(
                "awk -F: '$3 == 0 {print $1}' /etc/passwd"
            )
            
            if result.exit_code == 0:
                for line in result.stdout.strip().split('\n'):
                    account_name = line.strip()
                    if account_name:
                        is_shared = account_name.lower() in ['root', 'admin', 'administrator']
                        accounts.append(AccountInfo(
                            account_name=account_name,
                            type="built_in_privileged" if account_name == "root" else "user_created_admin",
                            is_shared_suspected=is_shared,
                            last_logon=None,
                            password_last_set=None
                        ))
            
            # Get sudo users
            result = self.connection.execute_command(
                "grep -E '^[^#].*ALL.*ALL' /etc/sudoers /etc/sudoers.d/* 2>/dev/null | awk '{print $1}' | sort -u"
            )
            
            if result.exit_code == 0:
                for line in result.stdout.strip().split('\n'):
                    account_name = line.strip()
                    if account_name and not any(a.account_name == account_name for a in accounts):
                        is_shared = account_name.lower() in ['admin', 'administrator', 'sysadmin']
                        accounts.append(AccountInfo(
                            account_name=account_name,
                            type="user_created_admin",
                            is_shared_suspected=is_shared,
                            last_logon=None,
                            password_last_set=None
                        ))
            
            logger.debug(f"Found {len(accounts)} privileged accounts")
            return accounts
            
        except Exception as e:
            logger.error(f"Failed to get privileged accounts: {e}")
            raise RuntimeError(f"Failed to get privileged accounts: {e}")

    def is_domain_joined(self) -> bool:
        """Check if machine is joined to domain"""
        try:
            # Check for realm (FreeIPA/AD)
            result = self.connection.execute_command("which realm")
            if result.exit_code == 0:
                result = self.connection.execute_command("realm list")
                if result.exit_code == 0 and result.stdout.strip():
                    logger.debug("Machine is domain-joined (realm)")
                    return True
            
            # Check for sssd (common for domain-joined Linux)
            result = self.connection.execute_command("systemctl is-active sssd")
            if result.exit_code == 0 and "active" in result.stdout.lower():
                logger.debug("Machine is domain-joined (sssd)")
                return True
            
            logger.debug("Machine is not domain-joined")
            return False
            
        except Exception as e:
            logger.error(f"Failed to check domain membership: {e}")
            return False
    
    def get_hostname(self) -> str:
        """Get system hostname"""
        try:
            result = self.connection.execute_command("hostname")
            if result.exit_code == 0:
                return result.stdout.strip()
            else:
                logger.warning(f"Failed to get hostname: {result.stderr}")
                return "unknown"
        except Exception as e:
            logger.error(f"Failed to get hostname: {e}")
            return "unknown"
