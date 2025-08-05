#!/usr/bin/env python3
"""
Main entry point for the Enhanced Financial Forecast Application
"""
import sys
import os
import argparse
import logging
from pathlib import Path
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt

# Add the current directory to the Python path
sys.path.append(str(Path(__file__).parent.absolute()))

# Import the main application after setting up the path
from enhanced_app import EnhancedFinancialApp

def parse_arguments():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(description='Enhanced Financial Forecast Application')
    
    parser.add_argument('--debug', action='store_true', help='Enable debug mode')
    parser.add_argument('--db-path', type=str, default='financial_data.db',
                      help='Path to the SQLite database file')
    parser.add_argument('--log-level', type=str, default='INFO',
                      choices=['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'],
                      help='Set the logging level')
    parser.add_argument('--no-gui', action='store_true',
                      help='Run in headless mode (for testing)')
    
    return parser.parse_args()

def setup_logging(log_level: str = 'INFO'):
    """Configure logging for the application"""
    log_dir = Path('logs')
    log_dir.mkdir(exist_ok=True)
    
    log_file = log_dir / 'financial_forecast.log'
    
    # Configure root logger
    logging.basicConfig(
        level=getattr(logging, log_level),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler()
        ]
    )
    
    # Suppress noisy loggers
    for logger_name in ['matplotlib', 'PIL']:
        logging.getLogger(logger_name).setLevel(logging.WARNING)

def main():
    """Main application entry point"""
    # Parse command line arguments
    args = parse_arguments()
    
    # Set up logging
    setup_logging(args.log_level)
    logger = logging.getLogger(__name__)
    
    try:
        logger.info("Starting Enhanced Financial Forecast Application")
        logger.debug(f"Command line arguments: {args}")
        
        if not args.no_gui:
            # Create and run the application
            app = QApplication(sys.argv)
            
            # Set application style
            app.setStyle('Fusion')
            
            # Create and show the main window
            window = EnhancedFinancialApp()
            window.show()
            
            # Set up application termination
            sys.exit(app.exec())
        else:
            # Headless mode for testing/automation
            logger.info("Running in headless mode")
            # Add your headless mode logic here
            
    except Exception as e:
        logger.critical(f"Fatal error: {e}", exc_info=True)
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
