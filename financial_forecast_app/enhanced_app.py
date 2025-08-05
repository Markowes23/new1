"""Enhanced Financial Forecast Application.

Advanced cryptocurrency and stock trading platform with ML-powered
predictions.

This module exposes the :func:`main` entry point used by the
``finforecast`` GUI script declared in ``pyproject.toml``. Environment
variables are loaded on import via :func:`dotenv.load_dotenv`, allowing
users to provide API keys or a desired log level in a ``.env`` file. The
application relies on the standard :mod:`logging` configuration; adjust
it before calling :func:`main` (for example, by setting ``LOGLEVEL`` or
invoking :func:`logging.basicConfig`).
"""

import sys
import os
import json
import sqlite3
import threading
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import warnings
import logging
warnings.filterwarnings('ignore')

# Core libraries
import pandas as pd
import numpy as np
from scipy import stats
import requests
from dotenv import load_dotenv

# PyQt6 for GUI
from PyQt6.QtWidgets import *
from PyQt6.QtCore import *
from PyQt6.QtGui import *

# Visualization
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import matplotlib.dates as mdates
import seaborn as sns
import pyqtgraph as pg

# Financial data
import yfinance as yf
from pycoingecko import CoinGeckoAPI

# Machine Learning & AI
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler, MinMaxScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, r2_score

# Technical Analysis
import ta
from ta.trend import SMAIndicator, EMAIndicator, MACD
from ta.momentum import RSIIndicator, StochasticOscillator
from ta.volatility import BollingerBands

# Sentiment Analysis
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from textblob import TextBlob

# Load environment variables
load_dotenv()

# Initialize APIs
cg = CoinGeckoAPI()
analyzer = SentimentIntensityAnalyzer()

# Configuration
CONFIG = {
    'refresh_interval': 30,
    'prediction_days': 30,
    'max_news_articles': 100,
    'default_symbols': ['BTC-USD', 'ETH-USD', 'SOL-USD', 'ADA-USD', 'DOT-USD'],
    'technical_indicators': ['SMA', 'EMA', 'RSI', 'MACD', 'BB', 'STOCH'],
    'ml_models': ['LSTM', 'RandomForest', 'GradientBoosting', 'Linear'],
    # Frequency (seconds) for refreshing news sentiment data
    'news_refresh_interval': 300
}

class DatabaseManager:
    """Handles all database operations"""
    
    def __init__(self, db_path='financial_data.db'):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize database tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS price_data (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                timestamp DATETIME NOT NULL,
                open REAL, high REAL, low REAL, close REAL, volume REAL,
                UNIQUE(symbol, timestamp)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS portfolio (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                quantity REAL NOT NULL,
                avg_price REAL NOT NULL,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()

class MLPredictor:
    """Advanced machine learning prediction engine"""
    
    def __init__(self):
        self.models = {}
        self.scalers = {}
        self.is_trained = {}
        
    def prepare_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Prepare features for ML models"""
        features = df.copy()
        
        # Technical indicators
        features['sma_20'] = ta.trend.sma_indicator(df['Close'], window=20)
        features['sma_50'] = ta.trend.sma_indicator(df['Close'], window=50)
        features['ema_12'] = ta.trend.ema_indicator(df['Close'], window=12)
        features['rsi'] = ta.momentum.rsi(df['Close'])
        features['macd'] = ta.trend.macd_diff(df['Close'])
        
        # Price-based features
        features['price_change'] = df['Close'].pct_change()
        features['high_low_ratio'] = df['High'] / df['Low']
        features['volume_price_ratio'] = df['Volume'] / df['Close']
        
        # Lag features
        for lag in [1, 2, 3, 5]:
            features[f'close_lag_{lag}'] = df['Close'].shift(lag)
        
        return features.dropna()
    
    def train_ensemble_model(self, symbol: str, data: pd.DataFrame):
        """Train ensemble of traditional ML models"""
        features = self.prepare_features(data)
        
        feature_cols = [col for col in features.columns if col not in ['Close', 'Open', 'High', 'Low']]
        X = features[feature_cols].fillna(0)
        y = features['Close']
        
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        
        models = {
            'rf': RandomForestRegressor(n_estimators=100, random_state=42),
            'gb': GradientBoostingRegressor(n_estimators=100, random_state=42),
            'lr': LinearRegression()
        }
        
        trained_models = {}
        for name, model in models.items():
            model.fit(X_train_scaled, y_train)
            trained_models[name] = model
        
        self.models[f'{symbol}_ensemble'] = trained_models
        self.scalers[f'{symbol}_ensemble'] = scaler
        self.is_trained[f'{symbol}_ensemble'] = True
        
        return trained_models
    
    def predict_price(self, symbol: str, data: pd.DataFrame, days_ahead: int = 7) -> Dict:
        """Generate price predictions using trained models"""
        predictions = {}
        
        if f'{symbol}_ensemble' in self.models and self.is_trained[f'{symbol}_ensemble']:
            models = self.models[f'{symbol}_ensemble']
            scaler = self.scalers[f'{symbol}_ensemble']
            
            features = self.prepare_features(data)
            feature_cols = [col for col in features.columns if col not in ['Close', 'Open', 'High', 'Low']]
            last_features = features[feature_cols].tail(1).fillna(0)
            last_features_scaled = scaler.transform(last_features)
            
            ensemble_predictions = []
            for name, model in models.items():
                pred = model.predict(last_features_scaled)[0]
                ensemble_predictions.append(pred)

            mean_pred = np.mean(ensemble_predictions)
            predictions['ensemble'] = mean_pred
            # Avoid division by zero and negative confidence values
            denom = abs(mean_pred) if mean_pred != 0 else 1e-9
            predictions['confidence'] = max(0.0, 1.0 - np.std(ensemble_predictions) / denom)

        return predictions

class DataFetcher(QThread):
    """Enhanced data fetcher with multiple sources and timeframes"""
    
    data_updated = pyqtSignal(dict)  # Emitted when new data is available
    error_occurred = pyqtSignal(str)  # Emitted when an error occurs
    progress_updated = pyqtSignal(int)  # Emits progress percentage
    news_updated = pyqtSignal(list)  # Emitted when new news articles are available
    
    def __init__(self):
        super().__init__()
        self.running = True
        self.symbols = CONFIG['default_symbols']
        self.db_manager = DatabaseManager()
        self.ml_predictor = MLPredictor()
        self.last_fetch_time = {}
        self.cache = {}
        self.cache_ttl = 300  # 5 minutes cache TTL
        
    def run(self):
        """Main data fetching loop with staggered updates"""
        last_full_update = 0
        last_news_update = 0
        
        while self.running:
            current_time = time.time()
            
            try:
                # Full data update (prices, predictions, etc.)
                if current_time - last_full_update >= CONFIG['refresh_interval']:
                    self.fetch_all_data()
                    last_full_update = current_time
                
                # News updates (less frequent)
                if current_time - last_news_update >= CONFIG['news_refresh_interval']:
                    self.fetch_news()
                    last_news_update = current_time
                
                # Sleep briefly to prevent high CPU usage
                time.sleep(1)
                
            except Exception as e:
                error_msg = f"Data fetching error: {str(e)}"
                self.error_occurred.emit(error_msg)
                logging.error(error_msg, exc_info=True)
                time.sleep(10)
    
    def fetch_all_data(self):
        """Fetch all required data for all symbols and timeframes"""
        current_time = time.time()
        all_data = {
            'prices': {},
            'predictions': {},
            'technical_analysis': {},
            'market_summary': {},
            'timestamp': current_time
        }
        
        total_symbols = len(self.symbols)
        
        for i, symbol in enumerate(self.symbols):
            try:
                progress = int((i / total_symbols) * 100)
                self.progress_updated.emit(progress)
                
                # Check if we have recent cached data
                cache_key = f"{symbol}_data"
                if cache_key in self.cache and (current_time - self.cache[cache_key]['timestamp']) < self.cache_ttl:
                    symbol_data = self.cache[cache_key]['data']
                else:
                    # Fetch price data for multiple timeframes
                    timeframes = ['1m', '5m', '15m', '1h', '1d']
                    price_data = {}
                    
                    for tf in timeframes:
                        try:
                            tf_data = self.fetch_price_data(symbol, period='7d' if tf != '1m' else '1d', interval=tf)
                            if tf_data is not None and not tf_data.empty:
                                price_data[tf] = tf_data
                        except Exception as e:
                            logging.error(f"Error fetching {symbol} {tf} data: {str(e)}")
                    
                    if not price_data:
                        continue
                        
                    # Generate predictions if we have enough data
                    predictions = {}
                    if '1h' in price_data and len(price_data['1h']) > 100:
                        try:
                            predictions = self.generate_predictions(symbol, price_data['1h'])
                        except Exception as e:
                            logging.error(f"Error generating predictions for {symbol}: {str(e)}")
                    
                    # Calculate technical indicators for each timeframe
                    technical_analysis = {}
                    for tf, data in price_data.items():
                        try:
                            technical_analysis[tf] = self.calculate_technical_indicators(data)
                        except Exception as e:
                            logging.error(f"Error calculating indicators for {symbol} {tf}: {str(e)}")
                    
                    symbol_data = {
                        'prices': price_data,
                        'predictions': predictions,
                        'technical_analysis': technical_analysis,
                        'last_updated': current_time
                    }
                    
                    # Cache the results
                    self.cache[cache_key] = {
                        'data': symbol_data,
                        'timestamp': current_time
                    }
                
                # Add symbol data to the main data structure
                all_data['prices'][symbol] = symbol_data['prices']
                all_data['predictions'][symbol] = symbol_data['predictions']
                all_data['technical_analysis'][symbol] = symbol_data['technical_analysis']
                
            except Exception as e:
                error_msg = f"Error processing {symbol}: {str(e)}"
                self.error_occurred.emit(error_msg)
                logging.error(error_msg, exc_info=True)
                continue
        
        # Calculate market summary
        try:
            all_data['market_summary'] = self.calculate_market_summary(all_data)
        except Exception as e:
            error_msg = f"Error calculating market summary: {str(e)}"
            self.error_occurred.emit(error_msg)
            logging.error(error_msg, exc_info=True)
        
        self.progress_updated.emit(100)
        self.data_updated.emit(all_data)
    
    def fetch_price_data(self, symbol: str, period: str = '1y', interval: str = '1d') -> pd.DataFrame:
        """
        Fetch price data from yfinance with caching and error handling
        
        Args:
            symbol: The symbol to fetch data for (e.g., 'BTC-USD')
            period: Data period to fetch (1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, ytd, max)
            interval: Data interval (1m, 2m, 5m, 15m, 30m, 60m, 90m, 1h, 1d, 5d, 1wk, 1mo, 3mo)
            
        Returns:
            pd.DataFrame: DataFrame with OHLCV data and timestamp index
        """
        cache_key = f"{symbol}_{period}_{interval}"
        current_time = time.time()
        
        # Check cache first
        if cache_key in self.cache:
            cached = self.cache[cache_key]
            if current_time - cached['timestamp'] < self.cache_ttl:
                return cached['data'].copy()
        
        try:
            ticker = yf.Ticker(symbol)
            
            # Adjust period if needed for the interval
            if interval in ['1m', '2m', '5m', '15m', '30m', '60m', '90m'] and period == '1y':
                period = '7d'  # yfinance limitation for intraday data
            
            # Fetch the data
            df = ticker.history(period=period, interval=interval, prepost=True)
            
            # Clean and prepare the data
            if not df.empty:
                # Ensure we have a datetime index
                if not isinstance(df.index, pd.DatetimeIndex):
                    df.index = pd.to_datetime(df.index)
                
                # Remove timezone information for consistency
                df.index = df.index.tz_localize(None)
                
                # Ensure all required columns exist
                required_columns = ['Open', 'High', 'Low', 'Close', 'Volume']
                for col in required_columns:
                    if col not in df.columns:
                        df[col] = np.nan
                
                # Sort by date (ascending)
                df = df.sort_index()
                
                # Cache the result
                self.cache[cache_key] = {
                    'data': df.copy(),
                    'timestamp': current_time
                }
                
                return df
            
            return pd.DataFrame()
        
        except Exception as e:
            print(f"Error fetching price data for {symbol}: {e}")
            return pd.DataFrame()
    
    def generate_predictions(self, symbol: str, data: pd.DataFrame) -> Dict:
        """
        Generate price predictions for multiple timeframes using ML models
        
        Args:
            symbol: The symbol to predict
            data: Historical price data
            
        Returns:
            Dictionary of predictions for different timeframes
        """
        if data.empty or len(data) < 100:
            return {}
            
        try:
            # Generate predictions for each timeframe
            predictions = {}
            
            for minutes in CONFIG['prediction_timeframes']:
                try:
                    # Convert minutes to days for the prediction horizon
                    days_ahead = max(1, int(minutes / (24 * 60)))
                    
                    # Get predictions from the ML model
                    pred = self.ml_predictor.predict_price(symbol, data, days_ahead=days_ahead)
                    
                    if pred and 'predicted_price' in pred:
                        # Calculate percentage change
                        current_price = data['Close'].iloc[-1]
                        predicted_price = pred['predicted_price']
                        pct_change = ((predicted_price / current_price) - 1) * 100
                        
                        # Determine trend direction
                        trend = 'up' if predicted_price > current_price else 'down'
                        
                        # Format the prediction
                        timeframe_str = self._format_timeframe(minutes)
                        predictions[timeframe_str] = {
                            'timeframe': timeframe_str,
                            'minutes': minutes,
                            'current_price': current_price,
                            'predicted_price': predicted_price,
                            'pct_change': pct_change,
                            'trend': trend,
                            'confidence': pred.get('confidence', 0.5),
                            'timestamp': time.time()
                        }
                        
                except Exception as e:
                    logging.error(f"Error predicting {symbol} for {minutes} minutes: {str(e)}")
                    continue
            
            return predictions
            
        except Exception as e:
            logging.error(f"Error generating predictions for {symbol}: {str(e)}", exc_info=True)
            return {}
    
    def _format_timeframe(self, minutes: int) -> str:
        """Convert minutes to human-readable timeframe string"""
        if minutes < 60:
            return f"{minutes}m"
        elif minutes < 1440:  # Less than 1 day
            hours = minutes // 60
            return f"{hours}h"
        elif minutes < 10080:  # Less than 1 week
            days = minutes // 1440
            return f"{days}d"
        elif minutes < 43800:  # Less than 1 month (average)
            weeks = minutes // 10080
            return f"{weeks}w"
        elif minutes < 525600:  # Less than 1 year
            months = minutes // 43800
            return f"{months}M"
        else:
            years = minutes // 525600
            return f"{years}y"
    
    def calculate_technical_indicators(self, data: pd.DataFrame) -> Dict:
        """
        Calculate a comprehensive set of technical indicators
        
        Args:
            data: DataFrame with OHLCV data and datetime index
            
        Returns:
            Dict containing calculated indicators
        """
        if data.empty:
            return {}
            
        indicators = {}
        close = data['Close']
        high = data['High']
        low = data['Low']
        volume = data['Volume']
        
        try:
            # 1. Trend Indicators
            # Moving Averages
            for period in CONFIG['indicators']['sma']:
                indicators[f'sma_{period}'] = ta.trend.SMAIndicator(close=close, window=period).sma_indicator()
            
            for period in CONFIG['indicators']['ema']:
                indicators[f'ema_{period}'] = ta.trend.EMAIndicator(close=close, window=period).ema_indicator()
            
            # MACD
            macd = ta.trend.MACD(
                close=close,
                window_slow=CONFIG['indicators']['macd']['slow'],
                window_fast=CONFIG['indicators']['macd']['fast'],
                window_sign=CONFIG['indicators']['macd']['signal']
            )
            indicators['macd'] = macd.macd()
            indicators['macd_signal'] = macd.macd_signal()
            indicators['macd_hist'] = macd.macd_diff()
            
            # 2. Momentum Indicators
            # RSI
            indicators['rsi'] = ta.momentum.RSIIndicator(
                close=close,
                window=CONFIG['indicators']['rsi']
            ).rsi()
            
            # Stochastic Oscillator
            stoch = ta.momentum.StochasticOscillator(
                high=high,
                low=low,
                close=close,
                window=CONFIG['indicators']['stoch']['k_window'],
                smooth_window=CONFIG['indicators']['stoch']['d_window']
            )
            indicators['stoch_k'] = stoch.stoch()
            indicators['stoch_d'] = stoch.stoch_signal()
            
            # 3. Volatility Indicators
            # Bollinger Bands
            bb = ta.volatility.BollingerBands(
                close=close,
                window=CONFIG['indicators']['bollinger']['window'],
                window_dev=CONFIG['indicators']['bollinger']['window_dev']
            )
            indicators['bb_high'] = bb.bollinger_hband()
            indicators['bb_mid'] = bb.bollinger_mavg()
            indicators['bb_low'] = bb.bollinger_lband()
            indicators['bb_width'] = (indicators['bb_high'] - indicators['bb_low']) / indicators['bb_mid']
            
            # ATR (Average True Range)
            indicators['atr'] = ta.volatility.AverageTrueRange(
                high=high,
                low=low,
                close=close,
                window=CONFIG['indicators']['atr']
            ).average_true_range()
            
            # 4. Volume Indicators
            # OBV (On-Balance Volume)
            indicators['obv'] = ta.volume.OnBalanceVolumeIndicator(
                close=close,
                volume=volume
            ).on_balance_volume()
            
            # 5. Trend Strength
            # ADX (Average Directional Index)
            adx = ta.trend.ADXIndicator(
                high=high,
                low=low,
                close=close,
                window=CONFIG['indicators']['adx']
            )
            indicators['adx'] = adx.adx()
            indicators['adx_pos'] = adx.adx_pos()
            indicators['adx_neg'] = adx.adx_neg()
            
            # 6. Other Indicators
            # CCI (Commodity Channel Index)
            indicators['cci'] = ta.trend.CCIIndicator(
                high=high,
                low=low,
                close=close,
                window=CONFIG['indicators']['cci']
            ).cci()
            
            # MFI (Money Flow Index)
            indicators['mfi'] = ta.volume.MFIIndicator(
                high=high,
                low=low,
                close=close,
                volume=volume,
                window=CONFIG['indicators']['mfi']
            ).money_flow_index()
            
            # 7. Ichimoku Cloud
            ichimoku = ta.trend.IchimokuIndicator(
                high=high,
                low=low,
                window1=9,
                window2=26,
                window3=52
            )
            indicators['ichimoku_conversion'] = ichimoku.ichimoku_conversion_line()
            indicators['ichimoku_base'] = ichimoku.ichimoku_base_line()
            indicators['ichimoku_a'] = ichimoku.ichimoku_a()
            indicators['ichimoku_b'] = ichimoku.ichimoku_b()
            
            # 8. Parabolic SAR
            indicators['parabolic_sar'] = ta.trend.PSARIndicator(
                high=high,
                low=low,
                close=close,
                step=CONFIG['indicators']['parabolic_sar']['step'],
                max_step=CONFIG['indicators']['parabolic_sar']['max_step']
            ).psar()
            
            # Convert all to float32 to reduce memory usage
            for key in indicators:
                if indicators[key] is not None:
                    indicators[key] = indicators[key].astype('float32')
            
            return indicators
            
        except Exception as e:
            logging.error(f"Error calculating technical indicators: {str(e)}")
            return {}
    
    def calculate_market_summary(self, all_data: Dict) -> Dict:
        """
        Calculate comprehensive market summary statistics
        
        Args:
            all_data: Dictionary containing price and prediction data for all symbols
            
        Returns:
            Dictionary with market summary statistics
        """
        summary = {
            'timestamp': time.time(),
            'total_symbols': len(all_data['prices']),
            'up': 0,
            'down': 0,
            'unchanged': 0,
            'volume_24h': 0,
            'market_cap': 0,
            'top_gainers': [],
            'top_losers': [],
            'most_volatile': [],
            'sector_performance': {},
            'fear_and_greed': self._calculate_fear_greed_index(),
            'market_sentiment': 'neutral'
        }
        
        symbol_data = []
        
        for symbol, price_data in all_data['prices'].items():
            try:
                # Default to daily data if available, otherwise use the first available timeframe
                timeframe_data = price_data.get('1d')
                if timeframe_data is None and price_data:
                    timeframe_data = next(iter(price_data.values()))
                
                if timeframe_data is None or len(timeframe_data) < 2:
                    continue
                
                # Get latest data point
                latest = timeframe_data.iloc[-1]
                prev = timeframe_data.iloc[-2] if len(timeframe_data) > 1 else latest
                
                # Calculate price change
                price_change = latest['Close'] - prev['Close']
                pct_change = (price_change / prev['Close']) * 100
                
                # Determine direction
                if abs(pct_change) < 0.01:  # Consider unchanged if change < 0.01%
                    summary['unchanged'] += 1
                elif pct_change > 0:
                    summary['up'] += 1
                else:
                    summary['down'] += 1
                
                # Calculate 24h volume in USD
                volume_24h = latest['Volume'] * latest['Close']
                summary['volume_24h'] += volume_24h
                
                # Store symbol data for ranking
                symbol_data.append({
                    'symbol': symbol,
                    'price': latest['Close'],
                    'change': price_change,
                    'pct_change': pct_change,
                    'volume': latest['Volume'],
                    'volume_24h': volume_24h,
                    'high_24h': latest.get('High', latest['Close']),
                    'low_24h': latest.get('Low', latest['Close'])
                })
                
            except Exception as e:
                logging.error(f"Error processing {symbol} for market summary: {str(e)}")
                continue
        
        # Sort and get top performers
        if symbol_data:
            # Top gainers (highest % increase)
            top_gainers = sorted(symbol_data, key=lambda x: x['pct_change'], reverse=True)[:5]
            summary['top_gainers'] = [{
                'symbol': x['symbol'],
                'price': x['price'],
                'pct_change': x['pct_change']
            } for x in top_gainers]
            
            # Top losers (highest % decrease)
            top_losers = sorted(symbol_data, key=lambda x: x['pct_change'])[:5]
            summary['top_losers'] = [{
                'symbol': x['symbol'],
                'price': x['price'],
                'pct_change': x['pct_change']
            } for x in top_losers]
            
            # Most volatile (highest average true range)
            most_volatile = sorted(symbol_data, key=lambda x: abs(x['high_24h'] - x['low_24h']) / x['price'], reverse=True)[:5]
            summary['most_volatile'] = [{
                'symbol': x['symbol'],
                'price': x['price'],
                'volatility': abs(x['high_24h'] - x['low_24h']) / x['price'] * 100
            } for x in most_volatile]
            
            # Update market sentiment based on various factors
            self._update_market_sentiment(summary, symbol_data)
        
        # Format large numbers
        summary['volume_24h_formatted'] = self._format_currency(summary['volume_24h'])
        
        return summary
class ModernChart(QWidget):
    """Advanced chart widget with indicators"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        self.current_data = None
        
    def setup_ui(self):
        """Setup chart UI"""
        layout = QVBoxLayout(self)
        
        # Chart controls
        controls_layout = QHBoxLayout()
        
        self.timeframe_combo = QComboBox()
        self.timeframe_combo.addItems(['1D', '1W', '1M', '3M', '6M', '1Y'])
        self.timeframe_combo.setCurrentText('1M')
        
        self.chart_type_combo = QComboBox()
        self.chart_type_combo.addItems(['Line', 'Candlestick', 'Area'])
        
        controls_layout.addWidget(QLabel('Timeframe:'))
        controls_layout.addWidget(self.timeframe_combo)
        controls_layout.addWidget(QLabel('Type:'))
        controls_layout.addWidget(self.chart_type_combo)
        controls_layout.addStretch()
        
        layout.addLayout(controls_layout)
        
        # Chart area
        self.figure = Figure(figsize=(12, 8), facecolor='#1e1e2d')
        self.canvas = FigureCanvas(self.figure)
        layout.addWidget(self.canvas)
        
    def update_data(self, symbol: str, data: pd.DataFrame, predictions: Dict = None):
        """Update chart with new data"""
        if data.empty:
            return
        
        self.current_data = data
        self.current_symbol = symbol
        self.predictions = predictions
        
        self.plot_data()
    
    def plot_data(self):
        """Plot price data with indicators"""
        self.figure.clear()
        
        # Create subplots
        gs = self.figure.add_gridspec(3, 1, height_ratios=[3, 1, 1], hspace=0.3)
        ax1 = self.figure.add_subplot(gs[0])  # Price
        ax2 = self.figure.add_subplot(gs[1])  # Volume
        ax3 = self.figure.add_subplot(gs[2])  # RSI
        
        data = self.current_data
        
        # Price chart
        ax1.plot(data.index, data['Close'], color='#00ff88', linewidth=2, label='Price')
        
        # Add SMA
        sma_20 = ta.trend.sma_indicator(data['Close'], window=20)
        sma_50 = ta.trend.sma_indicator(data['Close'], window=50)
        ax1.plot(data.index, sma_20, color='#ff6b6b', alpha=0.7, label='SMA 20')
        ax1.plot(data.index, sma_50, color='#4ecdc4', alpha=0.7, label='SMA 50')
        
        # Bollinger Bands
        bb = ta.volatility.BollingerBands(data['Close'])
        bb_upper = bb.bollinger_hband()
        bb_lower = bb.bollinger_lband()
        ax1.fill_between(data.index, bb_upper, bb_lower, alpha=0.1, color='gray')
        
        # Predictions
        if self.predictions and 'ensemble' in self.predictions:
            last_price = data['Close'].iloc[-1]
            pred_price = self.predictions['ensemble']
            ax1.axhline(y=pred_price, color='yellow', linestyle='--', alpha=0.8, label=f'Prediction: ${pred_price:.2f}')
        
        ax1.set_title(f'{self.current_symbol} - Price Chart', color='white', fontsize=14)
        ax1.set_ylabel('Price ($)', color='white')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # Volume chart
        ax2.bar(data.index, data['Volume'], color='#4ecdc4', alpha=0.6)
        ax2.set_ylabel('Volume', color='white')
        ax2.grid(True, alpha=0.3)
        
        # RSI chart
        rsi = ta.momentum.rsi(data['Close'])
        ax3.plot(data.index, rsi, color='#ff6b6b', linewidth=2)
        ax3.axhline(y=70, color='red', linestyle='--', alpha=0.5)
        ax3.axhline(y=30, color='green', linestyle='--', alpha=0.5)
        ax3.set_ylabel('RSI', color='white')
        ax3.set_ylim(0, 100)
        ax3.grid(True, alpha=0.3)
        
        # Style all axes
        for ax in [ax1, ax2, ax3]:
            ax.set_facecolor('#1e1e2d')
            ax.tick_params(colors='white')
            for spine in ax.spines.values():
                spine.set_color('#2a2a3a')
        
        self.canvas.draw()

class EnhancedFinancialApp(QMainWindow):
    """Main application window with enhanced features"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Advanced Financial Forecast Platform")
        self.setGeometry(100, 100, 1600, 1000)
        self.setMinimumSize(1400, 900)
        
        # Initialize data containers
        self.current_data = {}
        self.watchlist = CONFIG['default_symbols']
        
        # Apply modern dark theme
        self.apply_dark_theme()
        
        # Setup UI
        self.setup_ui()
        
        # Initialize data fetcher
        self.data_fetcher = DataFetcher()
        self.data_fetcher.data_updated.connect(self.update_all_data)
        self.data_fetcher.error_occurred.connect(self.show_error)
        self.data_fetcher.progress_updated.connect(self.update_progress)
        self.data_fetcher.start()
        
        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.status_bar.addPermanentWidget(self.progress_bar)
    
    def apply_dark_theme(self):
        """Apply modern dark theme"""
        self.setStyleSheet("""
            QMainWindow {
                background-color: #0d1117;
                color: #c9d1d9;
            }
            QTabWidget::pane {
                border: 1px solid #30363d;
                background-color: #161b22;
            }
            QTabBar::tab {
                background-color: #21262d;
                color: #c9d1d9;
                padding: 10px 20px;
                margin-right: 2px;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
            }
            QTabBar::tab:selected {
                background-color: #0969da;
                color: white;
            }
            QWidget {
                background-color: #161b22;
                color: #c9d1d9;
            }
            QPushButton {
                background-color: #238636;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 6px;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #2ea043;
            }
            QComboBox {
                background-color: #21262d;
                border: 1px solid #30363d;
                padding: 5px;
                border-radius: 6px;
            }
            QTableWidget {
                background-color: #0d1117;
                alternate-background-color: #161b22;
                gridline-color: #30363d;
            }
            QHeaderView::section {
                background-color: #21262d;
                color: #c9d1d9;
                padding: 10px;
                border: none;
                font-weight: 600;
            }
        """)
    
    def setup_ui(self):
        """Setup main UI"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QHBoxLayout(central_widget)
        
        # Left sidebar
        sidebar = self.create_sidebar()
        main_layout.addWidget(sidebar, 1)
        
        # Main content area
        content_area = self.create_content_area()
        main_layout.addWidget(content_area, 4)
    
    def create_sidebar(self):
        """Create left sidebar with controls"""
        sidebar = QFrame()
        sidebar.setMaximumWidth(300)
        sidebar.setStyleSheet("""
            QFrame {
                background-color: #0d1117;
                border-right: 1px solid #30363d;
            }
        """)
        
        layout = QVBoxLayout(sidebar)
        
        # Logo/Title
        title = QLabel("Financial Forecast Pro")
        title.setStyleSheet("""
            font-size: 18px;
            font-weight: bold;
            color: #58a6ff;
            padding: 20px;
        """)
        layout.addWidget(title)
        
        # Watchlist
        watchlist_group = QGroupBox("Watchlist")
        watchlist_layout = QVBoxLayout(watchlist_group)
        
        self.watchlist_widget = QListWidget()
        for symbol in self.watchlist:
            item = QListWidgetItem(symbol)
            self.watchlist_widget.addItem(item)
        
        self.watchlist_widget.itemClicked.connect(self.on_symbol_selected)
        watchlist_layout.addWidget(self.watchlist_widget)
        
        # Add symbol button
        add_symbol_btn = QPushButton("Add Symbol")
        add_symbol_btn.clicked.connect(self.add_symbol_dialog)
        watchlist_layout.addWidget(add_symbol_btn)
        
        layout.addWidget(watchlist_group)
        
        # Market Summary
        summary_group = QGroupBox("Market Summary")
        summary_layout = QVBoxLayout(summary_group)
        
        self.trending_up_label = QLabel("Trending Up: 0")
        self.trending_down_label = QLabel("Trending Down: 0")
        self.neutral_label = QLabel("Neutral: 0")
        
        summary_layout.addWidget(self.trending_up_label)
        summary_layout.addWidget(self.trending_down_label)
        summary_layout.addWidget(self.neutral_label)
        
        layout.addWidget(summary_group)
        
        # Settings
        settings_group = QGroupBox("Settings")
        settings_layout = QVBoxLayout(settings_group)
        
        refresh_btn = QPushButton("Refresh Data")
        refresh_btn.clicked.connect(self.refresh_data)
        settings_layout.addWidget(refresh_btn)
        
        layout.addWidget(settings_group)
        layout.addStretch()
        
        return sidebar
    
    def create_content_area(self):
        """Create main content area with tabs"""
        tab_widget = QTabWidget()
        
        # Chart tab
        self.chart_widget = ModernChart()
        tab_widget.addTab(self.chart_widget, "📈 Chart")
        
        # Portfolio tab
        portfolio_widget = self.create_portfolio_tab()
        tab_widget.addTab(portfolio_widget, "💼 Portfolio")
        
        # Predictions tab
        predictions_widget = self.create_predictions_tab()
        tab_widget.addTab(predictions_widget, "🔮 Predictions")
        
        # News tab
        news_widget = self.create_news_tab()
        tab_widget.addTab(news_widget, "📰 News")
        
        return tab_widget
    
    def create_portfolio_tab(self):
        """Create portfolio management tab"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Portfolio table
        self.portfolio_table = QTableWidget()
        self.portfolio_table.setColumnCount(6)
        self.portfolio_table.setHorizontalHeaderLabels([
            'Symbol', 'Quantity', 'Avg Price', 'Current Price', 'P&L', 'P&L %'
        ])
        self.portfolio_table.horizontalHeader().setStretchLastSection(True)
        
        layout.addWidget(self.portfolio_table)
        
        # Add position button
        add_position_btn = QPushButton("Add Position")
        add_position_btn.clicked.connect(self.add_position_dialog)
        layout.addWidget(add_position_btn)
        
        return widget
    
    def create_predictions_tab(self):
        """Create predictions tab"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Predictions table
        self.predictions_table = QTableWidget()
        self.predictions_table.setColumnCount(4)
        self.predictions_table.setHorizontalHeaderLabels([
            'Symbol', 'Current Price', 'Predicted Price', 'Confidence'
        ])
        self.predictions_table.horizontalHeader().setStretchLastSection(True)
        
        layout.addWidget(self.predictions_table)
        
        return widget
    
    def create_news_tab(self):
        """Create news tab"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # News list
        self.news_list = QListWidget()
        layout.addWidget(self.news_list)
        
        return widget
    
    def on_symbol_selected(self, item):
        """Handle symbol selection"""
        symbol = item.text()
        if symbol in self.current_data.get('prices', {}):
            price_data = self.current_data['prices'][symbol]
            predictions = self.current_data.get('predictions', {}).get(symbol, {})
            self.chart_widget.update_data(symbol, price_data, predictions)
    
    def update_all_data(self, data):
        """Update all UI components with new data"""
        self.current_data = data
        
        # Update market summary
        summary = data.get('market_summary', {})
        self.trending_up_label.setText(f"Trending Up: {summary.get('trending_up', 0)}")
        self.trending_down_label.setText(f"Trending Down: {summary.get('trending_down', 0)}")
        self.neutral_label.setText(f"Neutral: {summary.get('neutral', 0)}")
        
        # Update predictions table
        self.update_predictions_table(data)
        
        # Update chart if symbol is selected
        current_item = self.watchlist_widget.currentItem()
        if current_item:
            self.on_symbol_selected(current_item)
    
    def update_predictions_table(self, data):
        """Update predictions table"""
        predictions = data.get('predictions', {})
        prices = data.get('prices', {})
        
        self.predictions_table.setRowCount(len(predictions))
        
        for row, (symbol, pred_data) in enumerate(predictions.items()):
            self.predictions_table.setItem(row, 0, QTableWidgetItem(symbol))
            
            if symbol in prices and not prices[symbol].empty:
                current_price = prices[symbol]['Close'].iloc[-1]
                self.predictions_table.setItem(row, 1, QTableWidgetItem(f"${current_price:.2f}"))
                
                if 'ensemble' in pred_data:
                    pred_price = pred_data['ensemble']
                    confidence = pred_data.get('confidence', 0.5)
                    
                    self.predictions_table.setItem(row, 2, QTableWidgetItem(f"${pred_price:.2f}"))
                    self.predictions_table.setItem(row, 3, QTableWidgetItem(f"{confidence:.2%}"))
    
    def update_progress(self, value):
        """Update progress bar"""
        if value == 0:
            self.progress_bar.setVisible(True)
        elif value == 100:
            self.progress_bar.setVisible(False)
        
        self.progress_bar.setValue(value)
    
    def show_error(self, error_msg):
        """Show error message"""
        self.status_bar.showMessage(f"Error: {error_msg}", 5000)
    
    def refresh_data(self):
        """Manually refresh data"""
        self.data_fetcher.fetch_all_data()
    
    def add_symbol_dialog(self):
        """Show add symbol dialog"""
        symbol, ok = QInputDialog.getText(self, 'Add Symbol', 'Enter symbol (e.g., AAPL):')
        if ok and symbol:
            symbol = symbol.upper()
            if symbol not in self.watchlist:
                self.watchlist.append(symbol)
                self.watchlist_widget.addItem(symbol)
                self.data_fetcher.symbols = self.watchlist
    
    def add_position_dialog(self):
        """Show add position dialog"""
        dialog = QDialog(self)
        dialog.setWindowTitle("Add Position")
        layout = QFormLayout(dialog)
        
        symbol_input = QLineEdit()
        quantity_input = QLineEdit()
        price_input = QLineEdit()
        
        layout.addRow("Symbol:", symbol_input)
        layout.addRow("Quantity:", quantity_input)
        layout.addRow("Average Price:", price_input)
        
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addRow(buttons)
        
        if dialog.exec() == QDialog.DialogCode.Accepted:
            # Add position logic here
            pass


def main() -> int:
    """Start the Enhanced Financial Forecast GUI.

    This function serves as the entry point for the :mod:`finforecast`
    console script defined in ``pyproject.toml``. It initialises a Qt
    application, applies the ``Fusion`` style for a consistent cross-
    platform appearance and launches :class:`EnhancedFinancialApp`.

    Environment variables from a ``.env`` file are loaded when the
    module is imported. Configure any required API keys or logging
    preferences (for example via ``LOGLEVEL`` or
    :func:`logging.basicConfig`) before invoking this function.

    Returns
    -------
    int
        The Qt application's exit status code.
    """
    app = QApplication(sys.argv)
    app.setStyle('Fusion')

    window = EnhancedFinancialApp()
    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
