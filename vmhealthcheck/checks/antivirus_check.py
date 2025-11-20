"""
Antivirus check module
"""
import logging
from datetime import datetime, timedelta
from ..checkengine import CheckResult, CheckStatus
from .base import CheckModule, CheckContext
from ..sudo_helper import get_sudo_prefix


logger = logging.getLogger(__name__)


class AntivirusCheck(CheckModule):
    """Antivirus compliance check"""
    
    def name(self) -> str:
        return "antivirus"
    
    def _check_eset_activation(self, ctx: CheckContext) -> dict:
        """
        Check ESET activation status
        
        Returns:
            dict with activation info
        """
        activation_info = {
            "is_activated": False,
            "activation_message": "Unknown"
        }
        
        try:
            if ctx.vm.os_type == 'linux':
                # Check for ESET on Linux
                sudo_prefix = get_sudo_prefix(ctx.vm.sudo_password)
                
                # Try to get license info
                result = ctx.connection.execute_command(
                    f"{sudo_prefix} /opt/eset/efs/bin/lic --list 2>&1"
                )
                
                if result.exit_code == 0:
                    output = result.stdout.lower()
                    if "valid" in output or "active" in output:
                        activation_info["is_activated"] = True
                        activation_info["activation_message"] = "Product is activated"
                    else:
                        activation_info["activation_message"] = "Product is not activated"
                else:
                    # Try update command to check activation
                    result = ctx.connection.execute_command(
                        f"{sudo_prefix} /opt/eset/efs/bin/upd --update 2>&1"
                    )
                    output = result.stdout + result.stderr
                    if "not activated" in output.lower():
                        activation_info["activation_message"] = "Product is not activated"
                    elif result.exit_code == 0:
                        activation_info["is_activated"] = True
                        activation_info["activation_message"] = "Product is activated"
        except Exception as e:
            logger.debug(f"Could not check ESET activation: {e}")
            activation_info["activation_message"] = f"Could not verify activation: {str(e)}"
        
        return activation_info
    
    def execute(self, ctx: CheckContext) -> CheckResult:
        try:
            av_info = ctx.os_probe.get_av_info()
            
            def_age_threshold = ctx.config.thresholds.av_definition_age_days
            scan_age_threshold = ctx.config.thresholds.av_scan_age_days
            
            now = datetime.now()
            def_age = (now - av_info.def_update_date).days
            scan_age = (now - av_info.last_full_scan_date).days
            
            def_compliant = def_age <= def_age_threshold
            scan_compliant = scan_age <= scan_age_threshold
            
            # Check ESET activation if it's ESET
            activation_info = {}
            if 'eset' in av_info.product.lower():
                activation_info = self._check_eset_activation(ctx)
            
            if def_compliant and scan_compliant:
                status = CheckStatus.NORMAL
                message = f"Antivirus compliant. Product: {av_info.product}"
            else:
                status = CheckStatus.ABNORMAL
                issues = []
                if not def_compliant:
                    issues.append(f"Definition update {def_age} days old (threshold: {def_age_threshold})")
                if not scan_compliant:
                    issues.append(f"Last scan {scan_age} days old (threshold: {scan_age_threshold})")
                message = f"Antivirus non-compliant: {'; '.join(issues)}"
            
            details = {
                "av_product": av_info.product,
                "av_def_update_date": av_info.def_update_date.isoformat(),
                "av_last_full_scan_date": av_info.last_full_scan_date.isoformat(),
                "av_def_status": "NORMAL" if def_compliant else "ABNORMAL",
                "av_scan_status": "NORMAL" if scan_compliant else "ABNORMAL"
            }
            
            # Add activation info if available
            if activation_info:
                details["eset_activation_status"] = activation_info["activation_message"]
                details["eset_is_activated"] = activation_info["is_activated"]
            
            return CheckResult(
                check_name=self.name(),
                status=status,
                details=details,
                message=message
            )
        except Exception as e:
            logger.error(f"Antivirus check failed: {e}")
            return CheckResult(
                check_name=self.name(),
                status=CheckStatus.NOT_APPLICABLE,
                details={},
                message=f"Unable to check antivirus: {str(e)}",
                error=e
            )
    
    def can_remediate(self) -> bool:
        """This check supports remediation"""
        return True
    
    def remediate(self, ctx: CheckContext) -> None:
        """
        Execute antivirus remediation (update definitions and/or trigger scan)
        
        Args:
            ctx: CheckContext with connection and VM info
        """
        logger.info(f"Executing antivirus remediation on {ctx.vm.vm_id}")
        
        # Get current AV info to determine what needs remediation
        av_info = ctx.os_probe.get_av_info()
        product = av_info.product.lower()
        
        # Determine remediation commands based on AV product and OS
        if ctx.vm.os_type == 'windows':
            if 'defender' in product:
                # Windows Defender
                update_cmd = "Update-MpSignature"
                scan_cmd = "Start-MpScan -ScanType FullScan"
            elif 'eset' in product:
                # ESET for Windows
                update_cmd = '"C:\\Program Files\\ESET\\ESET Security\\ecls.exe" /update'
                scan_cmd = '"C:\\Program Files\\ESET\\ESET Security\\ecls.exe" /scan-all'
            else:
                logger.warning(f"Unknown AV product: {product}, using generic commands")
                update_cmd = "# Update command not available"
                scan_cmd = "# Scan command not available"
        else:
            # Linux - get sudo prefix with password if available
            sudo_prefix = get_sudo_prefix(ctx.vm.sudo_password)
            
            if 'clamav' in product:
                update_cmd = f"{sudo_prefix} freshclam"
                scan_cmd = f"{sudo_prefix} clamscan -r /"
            elif 'eset' in product:
                # Check for ESET File Security (efs) or traditional ESET (esets)
                check_efs = ctx.connection.execute_command("test -f /opt/eset/efs/bin/upd && echo 'efs'")
                check_esets = ctx.connection.execute_command("test -f /opt/eset/esets/bin/esets_ctl && echo 'esets'")
                
                if check_efs.exit_code == 0 and 'efs' in check_efs.stdout:
                    # ESET File Security
                    update_cmd = f"{sudo_prefix} /opt/eset/efs/bin/upd"
                    scan_cmd = f"{sudo_prefix} /opt/eset/efs/bin/odscan /"
                    logger.info("Using ESET File Security (efs) commands")
                elif check_esets.exit_code == 0 and 'esets' in check_esets.stdout:
                    # Traditional ESET
                    update_cmd = f"{sudo_prefix} /opt/eset/esets/bin/esets_ctl update"
                    scan_cmd = f"{sudo_prefix} /opt/eset/esets/bin/esets_ctl scan /"
                    logger.info("Using ESET traditional (esets) commands")
                else:
                    logger.warning("ESET detected but control commands not found")
                    update_cmd = "# ESET update command not found"
                    scan_cmd = "# ESET scan command not found"
            else:
                logger.warning(f"Unknown AV product: {product}, using generic commands")
                update_cmd = "# Update command not available"
                scan_cmd = "# Scan command not available"
        
        # Execute update
        logger.info(f"Updating antivirus definitions: {update_cmd}")
        result = ctx.connection.execute_command(update_cmd)
        
        if result.exit_code != 0:
            # Check both stdout and stderr for error messages
            error_msg = result.stderr if result.stderr else result.stdout
            logger.error(f"Antivirus update failed: {error_msg}")
            
            # Check for specific error conditions
            if "not activated" in error_msg.lower():
                raise RuntimeError(f"AV update failed: Product is not activated. Please activate the antivirus product first.")
            elif "license" in error_msg.lower():
                raise RuntimeError(f"AV update failed: License issue detected. {error_msg}")
            else:
                raise RuntimeError(f"AV update failed: {error_msg}")
        
        logger.info("Antivirus definitions updated successfully")
        
        # Execute full scan (this may take a long time)
        logger.info(f"Starting full antivirus scan: {scan_cmd}")
        logger.warning("Full scan may take several hours to complete")
        
        # Note: In production, you might want to run this asynchronously
        result = ctx.connection.execute_command(scan_cmd)
        
        if result.exit_code != 0:
            error_msg = result.stderr if result.stderr else result.stdout
            logger.warning(f"Antivirus scan completed with warnings: {error_msg}")
        else:
            logger.info("Antivirus scan completed successfully")
