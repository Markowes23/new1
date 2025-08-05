#!/usr/bin/env python3
"""
Launch script for the Enhanced Financial Forecast Application
"""

import sys
import os
import subprocess
from pathlib import Path

def install_requirements():
    """Install required packages"""
    print("Installing required packages...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ Requirements installed successfully!")
    except subprocess.CalledProcessError as e:
        print(f"❌ Error installing requirements: {e}")
        return False
    return True

def check_environment():
    """Check if environment is properly set up"""
    print("Checking environment...")
    
    # Check Python version
    if sys.version_info < (3, 8):
        print("❌ Python 3.8 or higher is required")
        return False
    
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor} detected")
    
    # Check if requirements.txt exists
    if not Path("requirements.txt").exists():
        print("❌ requirements.txt not found")
        return False
    
    return True

def create_env_file():
    """Create .env file with API keys template"""
    env_path = Path(".env")
    
    if not env_path.exists():
        print("Creating .env file template...")
        env_content = """# API Keys for Enhanced Financial App
# Get your free API keys from the respective services

# NewsAPI (https://newsapi.org/)
NEWS_API_KEY=your_newsapi_key_here

# Twitter API v2 (https://developer.twitter.com/)
TWITTER_BEARER_TOKEN=your_twitter_bearer_token_here

# Alpha Vantage (https://www.alphavantage.co/)
ALPHA_VANTAGE_KEY=your_alpha_vantage_key_here

# Finnhub (https://finnhub.io/)
FINNHUB_KEY=your_finnhub_key_here

# Application Settings
REFRESH_INTERVAL=30
PREDICTION_DAYS=30
MAX_NEWS_ARTICLES=100
"""
        
        with open(env_path, 'w') as f:
            f.write(env_content)
        
        print("✅ .env file created. Please add your API keys for full functionality.")
    else:
        print("✅ .env file already exists")

def main():
    """Main launch function"""
    print("🚀 Enhanced Financial Forecast Application Launcher")
    print("=" * 50)
    
    # Check environment
    if not check_environment():
        sys.exit(1)
    
    # Install requirements
    if not install_requirements():
        sys.exit(1)
    
    # Create .env file
    create_env_file()
    
    print("\n" + "=" * 50)
    print("🎯 Launching Enhanced Financial Forecast Application...")
    print("=" * 50)
    
    try:
        # Import and run the enhanced app
        from enhanced_app import EnhancedFinancialApp
        from PyQt6.QtWidgets import QApplication
        
        app = QApplication(sys.argv)
        app.setStyle('Fusion')
        
        window = EnhancedFinancialApp()
        window.show()
        
        print("✅ Application launched successfully!")
        print("\nFeatures available:")
        print("📈 Real-time price charts with technical indicators")
        print("🤖 AI-powered price predictions using multiple ML models")
        print("📰 News sentiment analysis for market insights")
        print("💼 Portfolio management and tracking")
        print("🔔 Price alerts and notifications")
        print("📊 Advanced technical analysis tools")
        
        sys.exit(app.exec())
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("Please ensure all requirements are installed correctly.")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error launching application: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
