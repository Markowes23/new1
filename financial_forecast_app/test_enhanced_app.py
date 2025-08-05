"""
Unit tests for the Enhanced Financial Forecast Application
"""
import unittest
from unittest.mock import patch, MagicMock
import pandas as pd
import numpy as np
from enhanced_app import DatabaseManager, MLPredictor, DataFetcher

class TestDatabaseManager(unittest.TestCase):
    """Test cases for DatabaseManager class"""
    
    def setUp(self):
        """Set up test database"""
        self.db_manager = DatabaseManager(':memory:')
        
    def test_init_database(self):
        """Test database initialization"""
        # Verify tables are created
        with self.db_manager.conn:
            cursor = self.db_manager.conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [row[0] for row in cursor.fetchall()]
            self.assertIn('price_data', tables)
            self.assertIn('portfolio', tables)
            
    def test_save_price_data(self):
        """Test saving price data"""
        test_data = {
            'symbol': 'BTC-USD',
            'timestamp': '2023-01-01 00:00:00',
            'open': 42000.0,
            'high': 42500.0,
            'low': 41800.0,
            'close': 42250.0,
            'volume': 1000.0
        }
        self.db_manager.save_price_data(test_data)
        
        # Verify data was saved
        df = self.db_manager.get_price_data('BTC-USD', limit=1)
        self.assertEqual(len(df), 1)
        self.assertEqual(df.iloc[0]['symbol'], 'BTC-USD')
        self.assertEqual(df.iloc[0]['close'], 42250.0)


class TestMLPredictor(unittest.TestCase):
    """Test cases for MLPredictor class"""
    
    def setUp(self):
        """Set up test data"""
        self.predictor = MLPredictor()
        
        # Create sample price data
        np.random.seed(42)
        dates = pd.date_range('2023-01-01', periods=100)
        prices = np.cumsum(np.random.randn(100)) + 100
        self.sample_data = pd.DataFrame({
            'close': prices,
            'open': prices * 0.99,
            'high': prices * 1.01,
            'low': prices * 0.98,
            'volume': np.random.randint(1000, 10000, 100)
        }, index=dates)
        
    def test_prepare_features(self):
        """Test feature preparation"""
        features = self.predictor.prepare_features(self.sample_data)
        self.assertIsInstance(features, pd.DataFrame)
        self.assertGreater(len(features.columns), 10)  # Should have multiple features
        self.assertFalse(features.isnull().values.any())  # No NaN values
        
    @patch('sklearn.ensemble.RandomForestRegressor')
    def test_train_ensemble_model(self, mock_rf):
        """Test model training"""
        # Mock the model
        mock_model = MagicMock()
        mock_rf.return_value = mock_model
        
        # Test training
        self.predictor.train_ensemble_model('TEST', self.sample_data)
        self.assertIn('RandomForest', self.predictor.models)
        self.assertIn('RandomForest', self.predictor.scalers)
        
    def test_predict_price(self):
        """Test price prediction"""
        # Train model first
        self.predictor.train_ensemble_model('TEST', self.sample_data)
        
        # Test prediction
        predictions = self.predictor.predict_price('TEST', self.sample_data)
        self.assertIsInstance(predictions, dict)
        self.assertIn('RandomForest', predictions)


class TestDataFetcher(unittest.TestCase):
    """Test cases for DataFetcher class"""
    
    @patch('yfinance.Ticker.history')
    def test_fetch_price_data(self, mock_yfinance):
        """Test fetching price data"""
        # Mock yfinance response
        mock_data = pd.DataFrame({
            'Open': [40000, 40500],
            'High': [41000, 41500],
            'Low': [39500, 40000],
            'Close': [40500, 41000],
            'Volume': [1000, 1200]
        }, index=pd.date_range('2023-01-01', periods=2))
        mock_yfinance.return_value = mock_data
        
        # Test data fetching
        fetcher = DataFetcher()
        result = fetcher.fetch_price_data('BTC-USD')
        
        self.assertIsInstance(result, pd.DataFrame)
        self.assertEqual(len(result), 2)
        self.assertIn('close', result.columns)
        self.assertIn('volume', result.columns)
        
        # Verify yfinance was called with correct parameters
        mock_yfinance.assert_called_once()


if __name__ == '__main__':
    unittest.main()
