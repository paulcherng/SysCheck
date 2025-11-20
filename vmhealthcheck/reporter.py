"""
Report generation for VM health check results
"""
import json
import csv
import logging
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import List, Dict
from pathlib import Path


logger = logging.getLogger(__name__)


@dataclass
class VMCheckResult:
    """Result of all checks for a single VM"""
    vm_id: str
    display_name: str
    hostname: str
    os_type: str
    os_distro: str
    env_type: str
    timestamp: str
    checks: Dict


@dataclass
class CheckSummary:
    """Summary statistics for a check across all VMs"""
    normal_count: int
    abnormal_count: int
    not_applicable_count: int


@dataclass
class SummaryReport:
    """Summary report for all VMs"""
    total_vms: int
    check_summary: Dict[str, CheckSummary]
    generated_at: str


class Reporter:
    """Report generator for VM health check results"""
    
    def __init__(self):
        self.results: List[VMCheckResult] = []
    
    def add_result(self, result: VMCheckResult) -> None:
        """Add a VM check result"""
        self.results.append(result)
        logger.debug(f"Added result for VM: {result.vm_id}")
    
    def generate_summary(self) -> SummaryReport:
        """Generate summary statistics"""
        check_summary = {}
        
        # Collect all check names
        all_checks = set()
        for result in self.results:
            all_checks.update(result.checks.keys())
        
        # Calculate statistics for each check
        for check_name in all_checks:
            normal = 0
            abnormal = 0
            not_applicable = 0
            
            for result in self.results:
                if check_name in result.checks:
                    check_result = result.checks[check_name]
                    status = check_result.get('status', 'NOT_APPLICABLE')
                    
                    if status == 'NORMAL':
                        normal += 1
                    elif status == 'ABNORMAL':
                        abnormal += 1
                    else:
                        not_applicable += 1
            
            check_summary[check_name] = CheckSummary(
                normal_count=normal,
                abnormal_count=abnormal,
                not_applicable_count=not_applicable
            )
        
        return SummaryReport(
            total_vms=len(self.results),
            check_summary=check_summary,
            generated_at=datetime.now().isoformat()
        )
    
    def generate_json(self, output_path: str) -> None:
        """Export results to JSON file"""
        try:
            output_file = Path(output_path)
            output_file.parent.mkdir(parents=True, exist_ok=True)
            
            # Convert results to dict
            results_dict = []
            for result in self.results:
                result_dict = asdict(result)
                results_dict.append(result_dict)
            
            # Generate summary
            summary = self.generate_summary()
            summary_dict = {
                'total_vms': summary.total_vms,
                'generated_at': summary.generated_at,
                'check_summary': {
                    name: asdict(stats) 
                    for name, stats in summary.check_summary.items()
                }
            }
            
            # Write output
            output_data = {
                'summary': summary_dict,
                'results': results_dict
            }
            
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(output_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"JSON report generated: {output_file}")
            
        except Exception as e:
            logger.error(f"Failed to generate JSON report: {e}")
            raise
    
    def generate_csv(self, output_path: str) -> None:
        """Export results to CSV file"""
        try:
            output_file = Path(output_path)
            output_file.parent.mkdir(parents=True, exist_ok=True)
            
            with open(output_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                
                # Write header
                writer.writerow([
                    'VM ID', 'Display Name', 'OS Type', 'OS Distro', 'Env Type',
                    'Timestamp', 'Check Name', 'Status', 'Message'
                ])
                
                # Write data
                for result in self.results:
                    for check_name, check_result in result.checks.items():
                        writer.writerow([
                            result.vm_id,
                            result.display_name,
                            result.os_type,
                            result.os_distro,
                            result.env_type,
                            result.timestamp,
                            check_name,
                            check_result.get('status', 'NOT_APPLICABLE'),
                            check_result.get('message', '')
                        ])
            
            logger.info(f"CSV report generated: {output_file}")
            
        except Exception as e:
            logger.error(f"Failed to generate CSV report: {e}")
            raise
    
    def generate_excel(self, output_path: str) -> None:
        """Export results to Excel file"""
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill
            
            output_file = Path(output_path)
            output_file.parent.mkdir(parents=True, exist_ok=True)
            
            wb = Workbook()
            
            # Summary sheet
            ws_summary = wb.active
            ws_summary.title = "Summary"
            
            summary = self.generate_summary()
            
            ws_summary.append(['VM Health Check Summary'])
            ws_summary.append(['Total VMs', summary.total_vms])
            ws_summary.append(['Generated At', summary.generated_at])
            ws_summary.append([])
            ws_summary.append(['Check Name', 'Normal', 'Abnormal', 'Not Applicable'])
            
            for check_name, stats in summary.check_summary.items():
                ws_summary.append([
                    check_name,
                    stats.normal_count,
                    stats.abnormal_count,
                    stats.not_applicable_count
                ])
            
            # Details sheet
            ws_details = wb.create_sheet("Details")
            ws_details.append([
                'VM ID', 'Display Name', 'OS Type', 'Check Name', 'Status', 'Message'
            ])
            
            for result in self.results:
                for check_name, check_result in result.checks.items():
                    ws_details.append([
                        result.vm_id,
                        result.display_name,
                        result.os_type,
                        check_name,
                        check_result.get('status', 'NOT_APPLICABLE'),
                        check_result.get('message', '')
                    ])
            
            wb.save(output_file)
            logger.info(f"Excel report generated: {output_file}")
            
        except ImportError:
            logger.error("openpyxl not installed. Cannot generate Excel report.")
            raise
        except Exception as e:
            logger.error(f"Failed to generate Excel report: {e}")
            raise
