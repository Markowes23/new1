"""
Application configuration and constants
"""

# API Keys (should be stored in environment variables in production)
import os
from dotenv import load_dotenv

load_dotenv()

# Application configuration
CONFIG = {
    # Default symbols to track (cryptocurrencies and stocks)
    'default_symbols': [
        'BTC-USD', 'ETH-USD', 'BNB-USD', 'XRP-USD', 'SOL-USD',
        'ADA-USD', 'DOT-USD', 'DOGE-USD', 'AVAX-USD', 'MATIC-USD',
        'LTC-USD', 'LINK-USD', 'XLM-USD', 'UNI-USD', 'ATOM-USD',
        'AAVE-USD', 'XMR-USD', 'EOS-USD', 'ALGO-USD', 'VET-USD',
        'THETA-USD', 'FIL-USD', 'TRX-USD', 'XEM-USD', 'CRO-USD'
    ],
    
    # Data refresh intervals (in seconds)
    'refresh_interval': 60,  # 1 minute
    'news_refresh_interval': 300,  # 5 minutes
    
    # API endpoints and keys
    'yfinance_interval': '5m',  # 5-minute candles for better granularity
    'yfinance_period': '7d',    # Default period for historical data
    'news_api_key': os.getenv('NEWS_API_KEY', ''),
    'coin_gecko_api_key': os.getenv('COIN_GECKO_API_KEY', ''),
    
    # Prediction timeframes (in minutes)
    'prediction_timeframes': [
        15,      # 15 minutes
        60,      # 1 hour
        180,     # 3 hours
        360,     # 6 hours
        720,     # 12 hours
        1440,    # 1 day
        10080,   # 1 week
        43800,   # 1 month (average)
        525600   # 1 year (average)
    ],
    
    # Technical indicators configuration
    'indicators': {
        'sma': [7, 25, 99],
        'ema': [7, 25, 99],
        'rsi': 14,
        'macd': {'fast': 12, 'slow': 26, 'signal': 9},
        'bollinger': {'window': 20, 'window_dev': 2},
        'stoch': {'k_window': 14, 'd_window': 3},
        'atr': 14,
        'obv': {},
        'adx': 14,
        'cci': 20,
        'mfi': 14,
        'stoch_rsi': {'k': 3, 'd': 3, 'window': 14},
        'ichimoku': {},
        'parabolic_sar': {'step': 0.02, 'max_step': 0.2}
    },
    
    # UI settings
    'theme': 'dark',
    'chart_theme': 'dark',
    'chart_height': 500,
    'chart_margin': 0.1,
    'chart_grid': True,
    
    # News settings
    'news_sources': ['coindesk', 'cointelegraph', 'decrypt', 'cryptonews'],
    'news_keywords': ['crypto', 'bitcoin', 'ethereum', 'blockchain', 'defi', 'nft'],
    'max_news_items': 20,
    
    # Prediction settings
    'prediction_models': ['lstm', 'random_forest', 'gradient_boosting', 'xgb', 'lightgbm'],
    'prediction_horizons': [1, 3, 7, 14, 30],  # in days
    'confidence_threshold': 0.6,
    
    # Risk management
    'max_position_size': 0.1,  # 10% of portfolio per position
    'stop_loss_pct': 0.05,    # 5% stop loss
    'take_profit_pct': 0.15,  # 15% take profit
}

# Timeframe mappings for human-readable display
TIMEFRAME_MAPPING = {
    '1m': '1 Minute',
    '5m': '5 Minutes',
    '15m': '15 Minutes',
    '30m': '30 Minutes',
    '1h': '1 Hour',
    '2h': '2 Hours',
    '4h': '4 Hours',
    '6h': '6 Hours',
    '12h': '12 Hours',
    '1d': '1 Day',
    '3d': '3 Days',
    '1w': '1 Week',
    '1M': '1 Month',
    '3M': '3 Months',
    '1y': '1 Year',
    'all': 'All Time'
}

# Color scheme for the application
COLORS = {
    'dark': {
        'background': '#1e1e2e',
        'surface': '#2a2a3a',
        'primary': '#bb86fc',
        'secondary': '#03dac6',
        'error': '#cf6679',
        'text_primary': '#e2e2e2',
        'text_secondary': '#a0a0a0',
        'divider': '#3a3a4a',
        'up': '#26a69a',
        'down': '#ef5350',
        'volume': '#7e57c2',
        'grid': '#3a3a4a',
        'axis': '#6d6d80',
    },
    'light': {
        'background': '#f5f5f5',
        'surface': '#ffffff',
        'primary': '#6200ee',
        'secondary': '#018786',
        'error': '#b00020',
        'text_primary': '#000000',
        'text_secondary': '#757575',
        'divider': '#e0e0e0',
        'up': '#4caf50',
        'down': '#f44336',
        'volume': '#9c27b0',
        'grid': '#e0e0e0',
        'axis': '#9e9e9e',
    }
}

# Default chart styles
CHART_STYLES = {
    'dark': {
        'background': '#1e1e2e',
        'foreground': '#e2e2e2',
        'grid': '#3a3a4a',
        'up': '#26a69a',
        'down': '#ef5350',
        'volume': '#7e57c2',
        'sma': '#ff9800',
        'ema': '#00bcd4',
        'rsi': '#9c27b0',
        'macd': '#2196f3',
        'signal': '#ff5722',
        'hist': '#4caf50',
        'bollinger': '#9c27b0',
        'atr': '#ff9800',
        'obv': '#3f51b5',
        'adx': '#e91e63',
        'cci': '#ff9800',
        'mfi': '#4caf50',
        'stoch': '#9c27b0',
        'ichimoku': {
            'conversion': '#2196f3',
            'base': '#ff5722',
            'leading_span_a': '#4caf50',
            'leading_span_b': '#f44336',
            'cloud': 'rgba(76, 175, 80, 0.2)'
        },
        'parabolic_sar': '#ffeb3b'
    },
    'light': {
        'background': '#ffffff',
        'foreground': '#000000',
        'grid': '#e0e0e0',
        'up': '#4caf50',
        'down': '#f44336',
        'volume': '#9c27b0',
        'sma': '#ff9800',
        'ema': '#00bcd4',
        'rsi': '#9c27b0',
        'macd': '#2196f3',
        'signal': '#ff5722',
        'hist': '#4caf50',
        'bollinger': '#9c27b0',
        'atr': '#ff9800',
        'obv': '#3f51b5',
        'adx': '#e91e63',
        'cci': '#ff9800',
        'mfi': '#4caf50',
        'stoch': '#9c27b0',
        'ichimoku': {
            'conversion': '#2196f3',
            'base': '#ff5722',
            'leading_span_a': '#4caf50',
            'leading_span_b': '#f44336',
            'cloud': 'rgba(76, 175, 80, 0.2)'
        },
        'parabolic_sar': '#ffc107'
    }
}
