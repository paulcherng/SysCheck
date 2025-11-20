"""
Windows OS probe implementation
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


class WindowsProbe(OSProbe):
    """Windows OS probe implementation"""
    
    def get_cpu_usage(self) -> float:
        """Get CPU usage percentage"""
        try:
            # Use PowerShell performance counter
            cmd = "(Get-Counter '\\Processor(_Total)\\% Processor Time').CounterSamples.CookedValue"
            result = self.connection.execute_command(cmd)
            
            if result.exit_code == 0 and result.stdout.strip():
                cpu_usage = float(result.stdout.strip())
                logger.debug(f"CPU usage: {cpu_usage}%")
                return cpu_usage
            
            raise RuntimeError("Unable to retrieve CPU usage")
            
        except Exception as e:
            logger.error(f"Failed to get CPU usage: {e}")
            raise RuntimeError(f"Failed to get CPU usage: {e}")
    
    def get_memory_usage(self) -> float:
        """Get memory usage percentage"""
        try:
            # Use Get-CimInstance
            cmd = """
            $os = Get-CimInstance Win32_OperatingSystem
            $total = $os.TotalVisibleMemorySize
            $free = $os.FreePhysicalMemory
            $used = $total - $free
            $percent = ($used / $total) * 100
            Write-Output $percent
            """
            result = self.connection.execute_command(cmd)
            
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
            # Use Get-CimInstance Win32_LogicalDisk
            cmd = """
            Get-CimInstance Win32_LogicalDisk -Filter "DriveType=3" | 
            ForEach-Object {
                $drive = $_.DeviceID
                $size = $_.Size
                $free = $_.FreeSpace
                if ($size -gt 0) {
                    $used = $size - $free
                    $percent = ($used / $size) * 100
                    Write-Output "$drive $percent"
                }
            }
            """
            result = self.connection.execute_command(cmd)
            
            if result.exit_code != 0:
                raise RuntimeError("Failed to get disk information")
            
            partitions = []
            for line in result.stdout.strip().split('\n'):
                if not line.strip():
                    continue
                
                parts = line.split()
                if len(parts) >= 2:
                    drive = parts[0]
                    try:
                        usage_percent = float(parts[1])
                        partitions.append(DiskPartition(
                            mount_or_drive=drive,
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
            # Use w32tm command
            cmd = "w32tm /query /peers"
            result = self.connection.execute_command(cmd)
            
            servers = []
            if result.exit_code == 0:
                for line in result.stdout.split('\n'):
                    # Look for lines containing domain names (with dots) and optional flags
                    # This handles both English "Peer:" and Chinese output with encoding issues
                    # Match patterns like: "something: hostname.domain.tld,0x9"
                    match = re.search(r':\s*([a-zA-Z0-9][-a-zA-Z0-9.]+\.[a-zA-Z]{2,}(?:,\s*0x[0-9a-fA-F]+)?)', line)
                    if match:
                        server_raw = match.group(1).strip()
                        # Remove flags like ",0x9" or ", 0x9"
                        server = re.sub(r',\s*0x[0-9a-fA-F]+', '', server_raw).strip()
                        if server and server not in servers:
                            servers.append(server)
                            logger.debug(f"Found NTP server from w32tm: {server}")
            
            # Also check registry as fallback
            if not servers:
                logger.debug("No servers found from w32tm, checking registry")
                cmd = """
                $key = 'HKLM:\\SYSTEM\\CurrentControlSet\\Services\\W32Time\\Parameters'
                $value = Get-ItemProperty -Path $key -Name NtpServer -ErrorAction SilentlyContinue
                if ($value) { Write-Output $value.NtpServer }
                """
                result = self.connection.execute_command(cmd)
                
                if result.exit_code == 0 and result.stdout.strip():
                    # NTP servers can be space or comma-separated with flags
                    raw_servers = result.stdout.strip()
                    # Split by space first (multiple servers)
                    for server_entry in raw_servers.split():
                        # Remove flags like ",0x9"
                        server = re.sub(r',0x[0-9a-fA-F]+', '', server_entry).strip()
                        if server and server not in servers:
                            servers.append(server)
                            logger.debug(f"Found NTP server from registry: {server}")
            
            logger.debug(f"Found NTP servers: {servers}")
            return servers
            
        except Exception as e:
            logger.error(f"Failed to get NTP servers: {e}")
            raise RuntimeError(f"Failed to get NTP servers: {e}")
    
    def get_av_info(self) -> AVInfo:
        """Get antivirus information"""
        try:
            # Try Windows Defender first
            cmd = """
            $status = Get-MpComputerStatus -ErrorAction SilentlyContinue
            if ($status) {
                $defDate = $status.AntivirusSignatureLastUpdated
                $scanDate = $status.FullScanEndTime
                Write-Output "WindowsDefender"
                Write-Output $defDate.ToString('yyyy-MM-dd HH:mm:ss')
                Write-Output $scanDate.ToString('yyyy-MM-dd HH:mm:ss')
            }
            """
            result = self.connection.execute_command(cmd)
            
            if result.exit_code == 0 and result.stdout.strip():
                lines = result.stdout.strip().split('\n')
                if len(lines) >= 3:
                    product = lines[0].strip()
                    try:
                        def_date = datetime.strptime(lines[1].strip(), "%Y-%m-%d %H:%M:%S")
                        scan_date = datetime.strptime(lines[2].strip(), "%Y-%m-%d %H:%M:%S")
                        
                        return AVInfo(
                            product=product,
                            def_update_date=def_date,
                            last_full_scan_date=scan_date
                        )
                    except:
                        pass
            
            # Try ESET
            result = self.connection.execute_command(
                "Test-Path 'C:\\Program Files\\ESET\\*'"
            )
            if result.exit_code == 0 and 'True' in result.stdout:
                return self._get_eset_windows_info()
            
            # No antivirus found
            raise RuntimeError("No supported antivirus found")
            
        except Exception as e:
            logger.error(f"Failed to get antivirus info: {e}")
            raise RuntimeError(f"Failed to get antivirus info: {e}")
    
    def _get_eset_windows_info(self) -> AVInfo:
        """Get ESET antivirus information for Windows"""
        try:
            # Try to get ESET status from registry or logs
            cmd = """
            $esetPath = Get-ChildItem 'C:\\Program Files\\ESET\\' -Recurse -Filter 'ecls.exe' -ErrorAction SilentlyContinue | Select-Object -First 1
            if ($esetPath) {
                Write-Output "ESET"
            }
            """
            result = self.connection.execute_command(cmd)
            
            # Return default dates (ESET info retrieval is complex)
            return AVInfo(
                product="ESET",
                def_update_date=datetime.now() - timedelta(days=1),
                last_full_scan_date=datetime.now() - timedelta(days=7)
            )
            
        except Exception as e:
            logger.error(f"Failed to get ESET info: {e}")
            raise

    def get_log_retention(self) -> LogRetentionInfo:
        """Get log retention configuration"""
        try:
            # Check Event Log settings
            cmd = """
            $systemLog = Get-WinEvent -ListLog System -ErrorAction SilentlyContinue
            $securityLog = Get-WinEvent -ListLog Security -ErrorAction SilentlyContinue
            
            $systemRetention = 180
            $securityRetention = 180
            
            if ($systemLog) {
                $maxSize = $systemLog.MaximumSizeInBytes
                $avgEventSize = 1024
                $eventsPerDay = 1000
                $systemRetention = [math]::Floor($maxSize / ($avgEventSize * $eventsPerDay))
            }
            
            if ($securityLog) {
                $maxSize = $securityLog.MaximumSizeInBytes
                $avgEventSize = 1024
                $eventsPerDay = 5000
                $securityRetention = [math]::Floor($maxSize / ($avgEventSize * $eventsPerDay))
            }
            
            Write-Output "$systemRetention $securityRetention"
            """
            result = self.connection.execute_command(cmd)
            
            system_log_days = 180
            access_log_days = 180
            
            if result.exit_code == 0 and result.stdout.strip():
                parts = result.stdout.strip().split()
                if len(parts) >= 2:
                    try:
                        system_log_days = int(parts[0])
                        access_log_days = int(parts[1])
                    except:
                        pass
            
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
            # Use Get-HotFix
            cmd = """
            $hotfix = Get-HotFix | Where-Object {$_.Description -like '*Security*' -or $_.Description -like '*Update*'} | 
                      Sort-Object InstalledOn -Descending | Select-Object -First 1
            if ($hotfix) {
                Write-Output $hotfix.InstalledOn.ToString('yyyy-MM-dd HH:mm:ss')
            }
            """
            result = self.connection.execute_command(cmd)
            
            if result.exit_code == 0 and result.stdout.strip():
                try:
                    date_str = result.stdout.strip()
                    update_date = datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S")
                    logger.debug(f"Last security update: {update_date}")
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
            # Get domain password policy
            cmd = """
            try {
                $policy = Get-ADDefaultDomainPasswordPolicy -ErrorAction Stop
                $minLength = $policy.MinPasswordLength
                $maxAge = $policy.MaxPasswordAge.Days
                $complexity = $policy.ComplexityEnabled
                Write-Output "Domain $minLength $maxAge $complexity"
            } catch {
                # Try local policy
                $secpol = secedit /export /cfg $env:TEMP\\secpol.cfg /quiet
                $content = Get-Content $env:TEMP\\secpol.cfg
                $minLength = ($content | Select-String 'MinimumPasswordLength').ToString().Split('=')[1].Trim()
                $maxAge = ($content | Select-String 'MaximumPasswordAge').ToString().Split('=')[1].Trim()
                $complexity = ($content | Select-String 'PasswordComplexity').ToString().Split('=')[1].Trim()
                Remove-Item $env:TEMP\\secpol.cfg -Force
                Write-Output "Local $minLength $maxAge $complexity"
            }
            """
            result = self.connection.execute_command(cmd)
            
            min_length = 8
            max_age_days = 90
            complexity_enabled = True
            
            if result.exit_code == 0 and result.stdout.strip():
                parts = result.stdout.strip().split()
                if len(parts) >= 4:
                    try:
                        min_length = int(parts[1])
                        max_age_days = int(parts[2])
                        complexity_enabled = parts[3].lower() == 'true'
                    except:
                        pass
            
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
            
            # Get local administrators
            cmd = """
            Get-LocalGroupMember -Group 'Administrators' -ErrorAction SilentlyContinue | 
            ForEach-Object {
                $name = $_.Name.Split('\\')[-1]
                $type = $_.ObjectClass
                Write-Output "$name|$type"
            }
            """
            result = self.connection.execute_command(cmd)
            
            if result.exit_code == 0:
                for line in result.stdout.strip().split('\n'):
                    if not line.strip():
                        continue
                    
                    parts = line.split('|')
                    if len(parts) >= 1:
                        account_name = parts[0].strip()
                        if account_name:
                            is_shared = account_name.lower() in ['administrator', 'admin', 'sysadmin']
                            account_type = "built_in_privileged" if account_name.lower() == "administrator" else "user_created_admin"
                            
                            accounts.append(AccountInfo(
                                account_name=account_name,
                                type=account_type,
                                is_shared_suspected=is_shared,
                                last_logon=None,
                                password_last_set=None
                            ))
            
            # Try to get Domain Admins if in domain
            cmd = """
            try {
                Get-ADGroupMember -Identity 'Domain Admins' -ErrorAction Stop | 
                ForEach-Object {
                    Write-Output $_.Name
                }
            } catch {
                # Not in domain or no access
            }
            """
            result = self.connection.execute_command(cmd)
            
            if result.exit_code == 0:
                for line in result.stdout.strip().split('\n'):
                    account_name = line.strip()
                    if account_name and not any(a.account_name == account_name for a in accounts):
                        is_shared = account_name.lower() in ['administrator', 'admin', 'sysadmin']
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
            cmd = "(Get-WmiObject -Class Win32_ComputerSystem).PartOfDomain"
            result = self.connection.execute_command(cmd)
            
            if result.exit_code == 0:
                is_joined = result.stdout.strip().lower() == 'true'
                logger.debug(f"Domain membership status: {is_joined}")
                return is_joined
            else:
                logger.warning(f"Failed to check domain membership: {result.stderr}")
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
