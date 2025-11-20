"""
CLI argument parsing for VM Health Checker
"""
import argparse
from dataclasses import dataclass
from typing import List


@dataclass
class CLIConfig:
    """Configuration from command-line arguments"""
    mode: str  # "remote" or "local"
    inventory_file: str
    config_file: str
    output_dir: str
    output_formats: List[str]  # ["json", "csv", "excel"]
    enable_remediation: bool
    verbose: bool


def parse_arguments() -> CLIConfig:
    """
    Parse command-line arguments and return CLIConfig
    
    Returns:
        CLIConfig: Parsed configuration
    """
    parser = argparse.ArgumentParser(
        description="VM Health Checker - System health and security compliance verification tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Remote mode - check multiple VMs from inventory
  %(prog)s --mode remote --inventory inventory.csv --config config.yaml --output ./output
  
  # Local mode - check current machine
  %(prog)s --mode local --config config.yaml --output ./output
  
  # Enable interactive remediation
  %(prog)s --mode remote --inventory inventory.csv --remediation
  
  # Generate multiple output formats
  %(prog)s --mode remote --inventory inventory.csv --format json csv excel
        """
    )
    
    # Required arguments
    parser.add_argument(
        "--mode",
        required=True,
        choices=["remote", "local"],
        help="Execution mode: 'remote' to check VMs from inventory, 'local' to check current machine"
    )
    
    # Optional arguments
    parser.add_argument(
        "--inventory",
        dest="inventory_file",
        default="",
        help="Path to VM inventory file (CSV or JSON). Required for remote mode."
    )
    
    parser.add_argument(
        "--config",
        dest="config_file",
        default="config/default_config.yaml",
        help="Path to configuration file (default: config/default_config.yaml)"
    )
    
    parser.add_argument(
        "--output",
        dest="output_dir",
        default="./output",
        help="Output directory for reports (default: ./output)"
    )
    
    parser.add_argument(
        "--format",
        dest="output_formats",
        nargs="+",
        choices=["json", "csv", "excel"],
        default=["json"],
        help="Output format(s) for reports. Default: json only. Use '--format json csv' for multiple formats."
    )
    
    parser.add_argument(
        "--remediation",
        dest="enable_remediation",
        action="store_true",
        help="Enable interactive remediation for failed checks"
    )
    
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose logging"
    )
    
    parser.add_argument(
        "--version",
        action="version",
        version="%(prog)s 1.0.0"
    )
    
    args = parser.parse_args()
    
    # Validate mode-specific requirements
    if args.mode == "remote" and not args.inventory_file:
        parser.error("--inventory is required when using remote mode")
    
    return CLIConfig(
        mode=args.mode,
        inventory_file=args.inventory_file,
        config_file=args.config_file,
        output_dir=args.output_dir,
        output_formats=args.output_formats,
        enable_remediation=args.enable_remediation,
        verbose=args.verbose
    )
