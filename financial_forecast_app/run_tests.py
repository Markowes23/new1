#!/usr/bin/env python3
"""
Test runner for the Enhanced Financial Forecast Application
"""
import sys
import unittest
import argparse
from pathlib import Path

# Add the project root to Python path
sys.path.insert(0, str(Path(__file__).parent.absolute()))

def run_tests(test_path=None, pattern='test_*.py', verbosity=2):
    """Run the test suite"""
    # Discover and run tests
    if test_path is None:
        test_path = str(Path(__file__).parent / 'tests')
    
    print(f"Running tests from: {test_path}")
    
    # Discover and run tests
    loader = unittest.TestLoader()
    suite = loader.discover(test_path, pattern=pattern)
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=verbosity)
    result = runner.run(suite)
    
    # Return success/failure status
    return result.wasSuccessful()

def main():
    """Main entry point for test runner"""
    parser = argparse.ArgumentParser(description='Run tests for the Financial Forecast Application')
    parser.add_argument('--path', type=str, default=None,
                      help='Path to test directory or file')
    parser.add_argument('--pattern', type=str, default='test_*.py',
                      help='Test file pattern (default: test_*.py)')
    parser.add_argument('-v', '--verbose', action='count', default=2,
                      help='Verbosity level (0=quiet, 1=normal, 2=verbose)')
    
    args = parser.parse_args()
    
    # Run tests
    success = run_tests(
        test_path=args.path,
        pattern=args.pattern,
        verbosity=args.verbose
    )
    
    # Exit with appropriate status code
    sys.exit(0 if success else 1)

if __name__ == '__main__':
    main()
