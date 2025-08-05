"""
Advanced Technical Indicators Module
Comprehensive collection of technical analysis indicators
"""

import numpy as np
import pandas as pd
import ta
from typing import Dict, List, Tuple
from scipy import stats
from sklearn.preprocessing import MinMaxScaler

class AdvancedIndicators:
    """Advanced technical indicators for financial analysis"""
    
    @staticmethod
    def ichimoku_cloud(data: pd.DataFrame, tenkan_period: int = 9, kijun_period: int = 26, 
                       senkou_span_b_period: int = 52, displacement: int = 26) -> Dict:
        """Calculate Ichimoku Cloud indicators"""
        high = data['High']
        low = data['Low']
        close = data['Close']
        
        # Tenkan-sen (Conversion Line)
        tenkan_sen = (high.rolling(window=tenkan_period).max() + 
                      low.rolling(window=tenkan_period).min()) / 2
        
        # Kijun-sen (Base Line)
        kijun_sen = (high.rolling(window=kijun_period).max() + 
                     low.rolling(window=kijun_period).min()) / 2
        
        # Senkou Span A (Leading Span A)
        senkou_span_a = ((tenkan_sen + kijun_sen) / 2).shift(displacement)
        
        # Senkou Span B (Leading Span B)
        senkou_span_b = ((high.rolling(window=senkou_span_b_period).max() + 
                          low.rolling(window=senkou_span_b_period).min()) / 2).shift(displacement)
        
        # Chikou Span (Lagging Span)
        chikou_span = close.shift(-displacement)
        
        return {
            'tenkan_sen': tenkan_sen,
            'kijun_sen': kijun_sen,
            'senkou_span_a': senkou_span_a,
            'senkou_span_b': senkou_span_b,
            'chikou_span': chikou_span
        }
    
    @staticmethod
    def fibonacci_retracement(data: pd.DataFrame, period: int = 100) -> Dict:
        """Calculate Fibonacci retracement levels"""
        close = data['Close']
        
        # Find swing high and low
        swing_high = close.rolling(window=period).max()
        swing_low = close.rolling(window=period).min()
        
        diff = swing_high - swing_low
        
        levels = {
            'level_0': swing_high,
            'level_236': swing_high - 0.236 * diff,
            'level_382': swing_high - 0.382 * diff,
            'level_500': swing_high - 0.500 * diff,
            'level_618': swing_high - 0.618 * diff,
            'level_786': swing_high - 0.786 * diff,
            'level_100': swing_low
        }
        
        return levels
    
    @staticmethod
    def pivot_points(data: pd.DataFrame) -> Dict:
        """Calculate pivot points and support/resistance levels"""
        high = data['High'].iloc[-1]
        low = data['Low'].iloc[-1]
        close = data['Close'].iloc[-1]
        
        # Standard Pivot Point
        pivot = (high + low + close) / 3
        
        # Support and Resistance levels
        r1 = 2 * pivot - low
        s1 = 2 * pivot - high
        r2 = pivot + (high - low)
        s2 = pivot - (high - low)
        r3 = high + 2 * (pivot - low)
        s3 = low - 2 * (high - pivot)
        
        return {
            'pivot': pivot,
            'r1': r1, 'r2': r2, 'r3': r3,
            's1': s1, 's2': s2, 's3': s3
        }
    
    @staticmethod
    def vwap(data: pd.DataFrame) -> pd.Series:
        """Volume Weighted Average Price"""
        typical_price = (data['High'] + data['Low'] + data['Close']) / 3
        return (typical_price * data['Volume']).cumsum() / data['Volume'].cumsum()
    
    @staticmethod
    def money_flow_index(data: pd.DataFrame, period: int = 14) -> pd.Series:
        """Money Flow Index (MFI)"""
        typical_price = (data['High'] + data['Low'] + data['Close']) / 3
        money_flow = typical_price * data['Volume']
        
        positive_flow = money_flow.where(typical_price > typical_price.shift(1), 0)
        negative_flow = money_flow.where(typical_price < typical_price.shift(1), 0)
        
        positive_mf = positive_flow.rolling(window=period).sum()
        negative_mf = negative_flow.rolling(window=period).sum()
        
        mfi = 100 - (100 / (1 + positive_mf / negative_mf))
        return mfi
    
    @staticmethod
    def williams_r(data: pd.DataFrame, period: int = 14) -> pd.Series:
        """Williams %R oscillator"""
        highest_high = data['High'].rolling(window=period).max()
        lowest_low = data['Low'].rolling(window=period).min()
        
        wr = -100 * (highest_high - data['Close']) / (highest_high - lowest_low)
        return wr
    
    @staticmethod
    def commodity_channel_index(data: pd.DataFrame, period: int = 20) -> pd.Series:
        """Commodity Channel Index (CCI)"""
        typical_price = (data['High'] + data['Low'] + data['Close']) / 3
        sma = typical_price.rolling(window=period).mean()
        mean_deviation = typical_price.rolling(window=period).apply(
            lambda x: np.mean(np.abs(x - x.mean()))
        )
        
        cci = (typical_price - sma) / (0.015 * mean_deviation)
        return cci
    
    @staticmethod
    def average_true_range(data: pd.DataFrame, period: int = 14) -> pd.Series:
        """Average True Range (ATR)"""
        high_low = data['High'] - data['Low']
        high_close = np.abs(data['High'] - data['Close'].shift())
        low_close = np.abs(data['Low'] - data['Close'].shift())
        
        true_range = np.maximum(high_low, np.maximum(high_close, low_close))
        atr = true_range.rolling(window=period).mean()
        
        return atr
    
    @staticmethod
    def supertrend(data: pd.DataFrame, period: int = 10, multiplier: float = 3.0) -> Dict:
        """SuperTrend indicator"""
        atr = AdvancedIndicators.average_true_range(data, period)
        hl2 = (data['High'] + data['Low']) / 2
        
        upper_band = hl2 + (multiplier * atr)
        lower_band = hl2 - (multiplier * atr)
        
        supertrend = pd.Series(index=data.index, dtype=float)
        direction = pd.Series(index=data.index, dtype=int)
        
        for i in range(1, len(data)):
            if data['Close'].iloc[i] <= lower_band.iloc[i-1]:
                supertrend.iloc[i] = lower_band.iloc[i]
                direction.iloc[i] = -1
            elif data['Close'].iloc[i] >= upper_band.iloc[i-1]:
                supertrend.iloc[i] = upper_band.iloc[i]
                direction.iloc[i] = 1
            else:
                supertrend.iloc[i] = supertrend.iloc[i-1]
                direction.iloc[i] = direction.iloc[i-1]
        
        return {'supertrend': supertrend, 'direction': direction}
    
    @staticmethod
    def parabolic_sar(data: pd.DataFrame, af_start: float = 0.02, af_increment: float = 0.02, 
                      af_max: float = 0.2) -> pd.Series:
        """Parabolic SAR indicator"""
        high = data['High']
        low = data['Low']
        close = data['Close']
        
        psar = pd.Series(index=data.index, dtype=float)
        bull = True
        af = af_start
        ep = low.iloc[0]
        hp = high.iloc[0]
        lp = low.iloc[0]
        
        psar.iloc[0] = high.iloc[0]
        
        for i in range(1, len(data)):
            if bull:
                psar.iloc[i] = psar.iloc[i-1] + af * (ep - psar.iloc[i-1])
                
                if high.iloc[i] > ep:
                    ep = high.iloc[i]
                    af = min(af + af_increment, af_max)
                
                if low.iloc[i] < psar.iloc[i]:
                    bull = False
                    psar.iloc[i] = ep
                    lp = low.iloc[i]
                    af = af_start
            else:
                psar.iloc[i] = psar.iloc[i-1] + af * (ep - psar.iloc[i-1])
                
                if low.iloc[i] < ep:
                    ep = low.iloc[i]
                    af = min(af + af_increment, af_max)
                
                if high.iloc[i] > psar.iloc[i]:
                    bull = True
                    psar.iloc[i] = ep
                    hp = high.iloc[i]
                    af = af_start
        
        return psar
    
    @staticmethod
    def elder_ray(data: pd.DataFrame, period: int = 13) -> Dict:
        """Elder Ray Index (Bull Power and Bear Power)"""
        ema = data['Close'].ewm(span=period).mean()
        
        bull_power = data['High'] - ema
        bear_power = data['Low'] - ema
        
        return {'bull_power': bull_power, 'bear_power': bear_power}
    
    @staticmethod
    def chaikin_oscillator(data: pd.DataFrame, fast_period: int = 3, slow_period: int = 10) -> pd.Series:
        """Chaikin Oscillator"""
        ad_line = ta.volume.acc_dist_index(data['High'], data['Low'], data['Close'], data['Volume'])
        
        fast_ema = ad_line.ewm(span=fast_period).mean()
        slow_ema = ad_line.ewm(span=slow_period).mean()
        
        chaikin_osc = fast_ema - slow_ema
        return chaikin_osc
    
    @staticmethod
    def keltner_channels(data: pd.DataFrame, period: int = 20, multiplier: float = 2.0) -> Dict:
        """Keltner Channels"""
        ema = data['Close'].ewm(span=period).mean()
        atr = AdvancedIndicators.average_true_range(data, period)
        
        upper_channel = ema + (multiplier * atr)
        lower_channel = ema - (multiplier * atr)
        
        return {
            'upper_channel': upper_channel,
            'middle_line': ema,
            'lower_channel': lower_channel
        }
    
    @staticmethod
    def donchian_channels(data: pd.DataFrame, period: int = 20) -> Dict:
        """Donchian Channels"""
        upper_channel = data['High'].rolling(window=period).max()
        lower_channel = data['Low'].rolling(window=period).min()
        middle_line = (upper_channel + lower_channel) / 2
        
        return {
            'upper_channel': upper_channel,
            'middle_line': middle_line,
            'lower_channel': lower_channel
        }
    
    @staticmethod
    def calculate_all_indicators(data: pd.DataFrame) -> Dict:
        """Calculate all available indicators"""
        indicators = {}
        
        try:
            # Basic indicators
            indicators['sma_20'] = ta.trend.sma_indicator(data['Close'], window=20)
            indicators['sma_50'] = ta.trend.sma_indicator(data['Close'], window=50)
            indicators['ema_12'] = ta.trend.ema_indicator(data['Close'], window=12)
            indicators['ema_26'] = ta.trend.ema_indicator(data['Close'], window=26)
            indicators['rsi'] = ta.momentum.rsi(data['Close'])
            indicators['macd'] = ta.trend.macd_diff(data['Close'])
            
            # Bollinger Bands
            bb = ta.volatility.BollingerBands(data['Close'])
            indicators['bb_upper'] = bb.bollinger_hband()
            indicators['bb_middle'] = bb.bollinger_mavg()
            indicators['bb_lower'] = bb.bollinger_lband()
            
            # Advanced indicators
            indicators['vwap'] = AdvancedIndicators.vwap(data)
            indicators['mfi'] = AdvancedIndicators.money_flow_index(data)
            indicators['williams_r'] = AdvancedIndicators.williams_r(data)
            indicators['cci'] = AdvancedIndicators.commodity_channel_index(data)
            indicators['atr'] = AdvancedIndicators.average_true_range(data)
            
            # Ichimoku Cloud
            ichimoku = AdvancedIndicators.ichimoku_cloud(data)
            indicators.update(ichimoku)
            
            # SuperTrend
            supertrend = AdvancedIndicators.supertrend(data)
            indicators.update(supertrend)
            
            # Parabolic SAR
            indicators['psar'] = AdvancedIndicators.parabolic_sar(data)
            
            # Elder Ray
            elder_ray = AdvancedIndicators.elder_ray(data)
            indicators.update(elder_ray)
            
            # Chaikin Oscillator
            indicators['chaikin_osc'] = AdvancedIndicators.chaikin_oscillator(data)
            
            # Keltner Channels
            keltner = AdvancedIndicators.keltner_channels(data)
            indicators.update(keltner)
            
            # Donchian Channels
            donchian = AdvancedIndicators.donchian_channels(data)
            indicators.update(donchian)
            
            # Fibonacci Retracement
            fibonacci = AdvancedIndicators.fibonacci_retracement(data)
            indicators.update(fibonacci)
            
            # Pivot Points
            pivot_points = AdvancedIndicators.pivot_points(data)
            indicators.update(pivot_points)
            
        except Exception as e:
            print(f"Error calculating indicators: {e}")
        
        return indicators
    
    @staticmethod
    def get_trading_signals(data: pd.DataFrame, indicators: Dict) -> Dict:
        """Generate trading signals based on indicators"""
        signals = {
            'buy_signals': [],
            'sell_signals': [],
            'overall_signal': 'HOLD',
            'signal_strength': 0.0
        }
        
        try:
            current_price = data['Close'].iloc[-1]
            signal_score = 0
            total_signals = 0
            
            # RSI signals
            if 'rsi' in indicators:
                rsi_current = indicators['rsi'].iloc[-1]
                if rsi_current < 30:
                    signals['buy_signals'].append('RSI Oversold')
                    signal_score += 1
                elif rsi_current > 70:
                    signals['sell_signals'].append('RSI Overbought')
                    signal_score -= 1
                total_signals += 1
            
            # MACD signals
            if 'macd' in indicators:
                macd_current = indicators['macd'].iloc[-1]
                macd_prev = indicators['macd'].iloc[-2]
                if macd_current > 0 and macd_prev <= 0:
                    signals['buy_signals'].append('MACD Bullish Crossover')
                    signal_score += 1
                elif macd_current < 0 and macd_prev >= 0:
                    signals['sell_signals'].append('MACD Bearish Crossover')
                    signal_score -= 1
                total_signals += 1
            
            # Bollinger Bands signals
            if all(key in indicators for key in ['bb_upper', 'bb_lower']):
                bb_upper = indicators['bb_upper'].iloc[-1]
                bb_lower = indicators['bb_lower'].iloc[-1]
                if current_price <= bb_lower:
                    signals['buy_signals'].append('Price at Lower Bollinger Band')
                    signal_score += 1
                elif current_price >= bb_upper:
                    signals['sell_signals'].append('Price at Upper Bollinger Band')
                    signal_score -= 1
                total_signals += 1
            
            # Moving Average signals
            if 'sma_20' in indicators and 'sma_50' in indicators:
                sma_20 = indicators['sma_20'].iloc[-1]
                sma_50 = indicators['sma_50'].iloc[-1]
                if sma_20 > sma_50 and current_price > sma_20:
                    signals['buy_signals'].append('Price Above Rising MA')
                    signal_score += 1
                elif sma_20 < sma_50 and current_price < sma_20:
                    signals['sell_signals'].append('Price Below Falling MA')
                    signal_score -= 1
                total_signals += 1
            
            # SuperTrend signals
            if 'supertrend' in indicators and 'direction' in indicators:
                st_direction = indicators['direction'].iloc[-1]
                if st_direction == 1:
                    signals['buy_signals'].append('SuperTrend Bullish')
                    signal_score += 1
                else:
                    signals['sell_signals'].append('SuperTrend Bearish')
                    signal_score -= 1
                total_signals += 1
            
            # Calculate overall signal
            if total_signals > 0:
                signal_strength = signal_score / total_signals
                signals['signal_strength'] = signal_strength
                
                if signal_strength > 0.3:
                    signals['overall_signal'] = 'BUY'
                elif signal_strength < -0.3:
                    signals['overall_signal'] = 'SELL'
                else:
                    signals['overall_signal'] = 'HOLD'
        
        except Exception as e:
            print(f"Error generating trading signals: {e}")
        
        return signals

class PatternRecognition:
    """Candlestick pattern recognition"""
    
    @staticmethod
    def is_doji(open_price: float, close_price: float, high_price: float, low_price: float, 
                threshold: float = 0.1) -> bool:
        """Detect Doji pattern"""
        body = abs(close_price - open_price)
        range_size = high_price - low_price
        return body <= threshold * range_size
    
    @staticmethod
    def is_hammer(open_price: float, close_price: float, high_price: float, low_price: float) -> bool:
        """Detect Hammer pattern"""
        body = abs(close_price - open_price)
        upper_shadow = high_price - max(open_price, close_price)
        lower_shadow = min(open_price, close_price) - low_price
        
        return (lower_shadow >= 2 * body and 
                upper_shadow <= 0.1 * body and 
                body > 0)
    
    @staticmethod
    def is_shooting_star(open_price: float, close_price: float, high_price: float, low_price: float) -> bool:
        """Detect Shooting Star pattern"""
        body = abs(close_price - open_price)
        upper_shadow = high_price - max(open_price, close_price)
        lower_shadow = min(open_price, close_price) - low_price
        
        return (upper_shadow >= 2 * body and 
                lower_shadow <= 0.1 * body and 
                body > 0)
    
    @staticmethod
    def detect_patterns(data: pd.DataFrame) -> List[Dict]:
        """Detect all candlestick patterns"""
        patterns = []
        
        for i in range(len(data)):
            row = data.iloc[i]
            open_price = row['Open']
            close_price = row['Close']
            high_price = row['High']
            low_price = row['Low']
            
            pattern_found = []
            
            if PatternRecognition.is_doji(open_price, close_price, high_price, low_price):
                pattern_found.append('Doji')
            
            if PatternRecognition.is_hammer(open_price, close_price, high_price, low_price):
                pattern_found.append('Hammer')
            
            if PatternRecognition.is_shooting_star(open_price, close_price, high_price, low_price):
                pattern_found.append('Shooting Star')
            
            if pattern_found:
                patterns.append({
                    'date': data.index[i],
                    'patterns': pattern_found,
                    'price': close_price
                })
        
        return patterns
