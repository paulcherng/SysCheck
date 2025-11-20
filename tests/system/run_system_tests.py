#!/usr/bin/env python3
"""
System Test Runner for VM Health Checker

This script orchestrates comprehensive system testing including:
- Functional tests in remote and local modes
- Output format validation
- Remediation workflow testing
- Performance and concurrency testing
- Security validation
- Error handling verification
"""

import argparse
import json
import logging
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from tests.system.test_functional import FunctionalTests
from tests.system.test_output_formats import OutputFormatTests
from tests.system.test_remediation import RemediationTests
from tests.system.test_performance import PerformanceTests
from tests.system.test_security import SecurityTests
from tests.system.test_error_handling import ErrorHandlingTests


class SystemTestRunner:
    """Orchestrates system testing execution."""
    
    def __init__(self, inventory_file: str, output_dir: str, verbose: bool = False):
        self.inventory_file = inventory_file
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.verbose = verbose
        
        # Setup logging
        log_level = logging.DEBUG if verbose else logging.INFO
        logging.basicConfig(
            level=log_level,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(self.output_dir / 'system_test_log.txt'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
        # Test results
        self.results = {
            'start_time': datetime.now().isoformat(),
            'inventory_file': inventory_file,
            'test_suites': {},
            'summary': {
                'total_tests': 0,
                'passed': 0,
                'failed': 0,
                'skipped': 0
            }
        }
    
    def load_inventory(self) -> Dict[str, Any]:
        """Load test inventory file."""
        self.logger.info(f"Loading inventory from {self.inventory_file}")
        try:
            with open(self.inventory_file, 'r') as f:
                inventory = json.load(f)
            self.logger.info(f"Loaded {len(inventory.get('vms', []))} VMs from inventory")
            return inventory
        except Exception as e:
            self.logger.error(f"Failed to load inventory: {e}")
            raise
    
    def run_test_suite(self, suite_name: str, test_class, inventory: Dict[str, Any]) -> Dict[str, Any]:
        """Run a test suite and collect results."""
        self.logger.info(f"\n{'='*80}")
        self.logger.info(f"Running {suite_name}")
        self.logger.info(f"{'='*80}\n")
        
        start_time = time.time()
        suite_results = {
            'name': suite_name,
            'start_time': datetime.now().isoformat(),
            'tests': [],
            'passed': 0,
            'failed': 0,
            'skipped': 0
        }
        
        try:
            # Initialize test suite
            test_instance = test_class(inventory, self.output_dir, self.verbose)
            
            # Run all test methods
            test_methods = [m for m in dir(test_instance) if m.startswith('test_')]
            
            for method_name in test_methods:
                test_result = self._run_test_method(test_instance, method_name)
                suite_results['tests'].append(test_result)
                
                if test_result['status'] == 'passed':
                    suite_results['passed'] += 1
                elif test_result['status'] == 'failed':
                    suite_results['failed'] += 1
                else:
                    suite_results['skipped'] += 1
        
        except Exception as e:
            self.logger.error(f"Test suite {suite_name} failed: {e}")
            suite_results['error'] = str(e)
        
        suite_results['duration'] = time.time() - start_time
        suite_results['end_time'] = datetime.now().isoformat()
        
        self.logger.info(f"\n{suite_name} Results:")
        self.logger.info(f"  Passed: {suite_results['passed']}")
        self.logger.info(f"  Failed: {suite_results['failed']}")
        self.logger.info(f"  Skipped: {suite_results['skipped']}")
        self.logger.info(f"  Duration: {suite_results['duration']:.2f}s\n")
        
        return suite_results
    
    def _run_test_method(self, test_instance, method_name: str) -> Dict[str, Any]:
        """Run a single test method."""
        self.logger.info(f"  Running {method_name}...")
        
        test_result = {
            'name': method_name,
            'start_time': datetime.now().isoformat(),
            'status': 'unknown'
        }
        
        start_time = time.time()
        
        try:
            method = getattr(test_instance, method_name)
            method()
            test_result['status'] = 'passed'
            self.logger.info(f"    ✓ {method_name} passed")
        
        except AssertionError as e:
            test_result['status'] = 'failed'
            test_result['error'] = str(e)
            self.logger.error(f"    ✗ {method_name} failed: {e}")
        
        except Exception as e:
            test_result['status'] = 'failed'
            test_result['error'] = str(e)
            self.logger.error(f"    ✗ {method_name} error: {e}")
        
        test_result['duration'] = time.time() - start_time
        test_result['end_time'] = datetime.now().isoformat()
        
        return test_result
    
    def run_all_tests(self, suites: List[str] = None):
        """Run all or specified test suites."""
        inventory = self.load_inventory()
        
        # Define available test suites
        available_suites = {
            'functional': FunctionalTests,
            'output_formats': OutputFormatTests,
            'remediation': RemediationTests,
            'performance': PerformanceTests,
            'security': SecurityTests,
            'error_handling': ErrorHandlingTests
        }
        
        # Determine which suites to run
        if suites:
            suites_to_run = {k: v for k, v in available_suites.items() if k in suites}
        else:
            suites_to_run = available_suites
        
        self.logger.info(f"Running {len(suites_to_run)} test suite(s)")
        
        # Run each test suite
        for suite_name, test_class in suites_to_run.items():
            suite_results = self.run_test_suite(suite_name, test_class, inventory)
            self.results['test_suites'][suite_name] = suite_results
            
            # Update summary
            self.results['summary']['total_tests'] += len(suite_results['tests'])
            self.results['summary']['passed'] += suite_results['passed']
            self.results['summary']['failed'] += suite_results['failed']
            self.results['summary']['skipped'] += suite_results['skipped']
        
        self.results['end_time'] = datetime.now().isoformat()
        
        # Save results
        self._save_results()
        
        # Print summary
        self._print_summary()
        
        # Return exit code
        return 0 if self.results['summary']['failed'] == 0 else 1
    
    def _save_results(self):
        """Save test results to JSON file."""
        results_file = self.output_dir / 'system_test_results.json'
        with open(results_file, 'w') as f:
            json.dump(self.results, f, indent=2)
        self.logger.info(f"\nTest results saved to {results_file}")
    
    def _print_summary(self):
        """Print test summary."""
        self.logger.info(f"\n{'='*80}")
        self.logger.info("SYSTEM TEST SUMMARY")
        self.logger.info(f"{'='*80}")
        self.logger.info(f"Total Tests: {self.results['summary']['total_tests']}")
        self.logger.info(f"Passed: {self.results['summary']['passed']}")
        self.logger.info(f"Failed: {self.results['summary']['failed']}")
        self.logger.info(f"Skipped: {self.results['summary']['skipped']}")
        
        if self.results['summary']['failed'] == 0:
            self.logger.info("\n✓ All tests passed!")
        else:
            self.logger.error(f"\n✗ {self.results['summary']['failed']} test(s) failed")
        
        self.logger.info(f"{'='*80}\n")


def main():
    parser = argparse.ArgumentParser(description='Run VM Health Checker system tests')
    parser.add_argument('--inventory', required=True, help='Path to test inventory JSON file')
    parser.add_argument('--output', default='test_results', help='Output directory for test results')
    parser.add_argument('--suite', action='append', help='Specific test suite to run (can be specified multiple times)')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')
    
    args = parser.parse_args()
    
    # Create test runner
    runner = SystemTestRunner(args.inventory, args.output, args.verbose)
    
    # Run tests
    exit_code = runner.run_all_tests(args.suite)
    
    sys.exit(exit_code)


if __name__ == '__main__':
    main()
