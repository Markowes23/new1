import sys
import os
import time 
import json
import requests
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from PyQt6.QtWidgets import (QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, QWidget, 
                            QLabel, QPushButton, QComboBox, QFrame, QTableWidget, 
                            QTableWidgetItem, QHeaderView, QTabWidget, QSplitter, 
                            QLineEdit, QScrollArea, QSizePolicy, QMenu, QFileDialog, QFormLayout, QMessageBox)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer, QSize, QPoint
from PyQt6.QtGui import (QIcon, QColor, QPixmap, QPainter, QLinearGradient, 
                        QPen, QAction, QFont, QFontDatabase)
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import numpy as np
import pandas as pd
import yfinance as yf
import sys
import os
from dotenv import load_dotenv
from pycoingecko import CoinGeckoAPI
import requests
from datetime import datetime, timedelta
import json
import webbrowser
load_dotenv()

# Initialize APIs
cg = CoinGeckoAPI()

class DataFetcher(QThread):
    data_updated = pyqtSignal(dict)
    error_occurred = pyqtSignal(str)
    
    def __init__(self):
        super().__init__()
        self.running = True
        self.refresh_interval = int(os.getenv('REFRESH_INTERVAL', 60))
        
    def run(self):
        while self.running:
            try:
                # Fetch all data in sequence with error handling for each
                portfolio_data = []
                market_data = []
                news_data = []
                
                # Use a timer to prevent hanging too long
                start_time = datetime.now()
                
                # Fetch each data type with individual error handling
                try:
                    portfolio_data = self.fetch_portfolio_data()
                except Exception as e:
                    self.error_occurred.emit(f"Portfolio data error: {str(e)}")
                
                # Check if we should continue
                if not self.running:
                    break
                    
                try:
                    market_data = self.fetch_market_data()
                except Exception as e:
                    self.error_occurred.emit(f"Market data error: {str(e)}")
                
                # Check if we should continue
                if not self.running:
                    break
                    
                try:
                    news_data = self.fetch_news()
                except Exception as e:
                    self.error_occurred.emit(f"News fetch error: {str(e)}")
                
                # Calculate time taken
                time_taken = (datetime.now() - start_time).total_seconds()
                
                # Combine all data
                data = {
                    'portfolio': portfolio_data,
                    'market': market_data,
                    'news': news_data
                }
                self.data_updated.emit(data)
                
                # Calculate sleep time, ensuring we don't sleep if we're already over the interval
                sleep_time = max(0, self.refresh_interval - time_taken)
                for _ in range(int(sleep_time)):
                    if not self.running:
                        break
                    time.sleep(1)
                
            except Exception as e:
                self.error_occurred.emit(f"Unexpected error in data fetcher: {str(e)}")
                # Prevent tight loop on repeated errors
                time.sleep(5)
    
    def fetch_portfolio_data(self):
        try:
            # Fetch real portfolio data from CoinGecko with timeout
            coins = ['bitcoin', 'ethereum', 'solana', 'cardano', 'polkadot']
            prices = cg.get_price(ids=coins, vs_currencies='usd', include_24hr_change=True, timeout=10)
            
            portfolio = []
            amounts = {
                'bitcoin': 0.5,
                'ethereum': 10,
                'solana': 50,
                'cardano': 1000,
                'polkadot': 100
            }
            
            for coin_id, amount in amounts.items():
                if coin_id in prices:
                    price = prices[coin_id]['usd']
                    change = prices[coin_id].get('usd_24h_change', 0)
                    value = amount * price
                    portfolio.append({
                        'name': coin_id.capitalize(),
                        'amount': amount,
                        'price': price,
                        'value': value,
                        'change': change
                    })
            
            return portfolio
            
        except Exception as e:
            self.error_occurred.emit(f"Error fetching portfolio: {str(e)}")
            return []
    
    def fetch_market_data(self):
        try:
            # Fetch market data from CoinGecko with timeout
            coins = cg.get_coins_markets(
                vs_currency='usd',
                order='market_cap_desc',
                per_page=10,
                page=1,
                sparkline=False,
                price_change_percentage='24h',
                timeout=10
            )
            
            market_data = []
            for coin in coins:
                market_data.append({
                    'symbol': coin['symbol'].upper(),
                    'price': coin['current_price'],
                    'change_24h': coin['price_change_percentage_24h'] / 100 if coin['price_change_percentage_24h'] is not None else 0,
                    'volume': coin['total_volume'],
                    'market_cap': coin['market_cap']
                })
                
            return market_data
            
        except Exception as e:
            self.error_occurred.emit(f"Error fetching market data: {str(e)}")
            return []
    
    def fetch_news(self):
        try:
            # Fetch financial news from NewsAPI with timeout
            api_key = os.getenv('NEWS_API_KEY')
            if not api_key or api_key == 'YOUR_NEWS_API_KEY':
                return []
                
            url = f"https://newsapi.org/v2/top-headlines?category=business&apiKey={api_key}&pageSize=5"
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            articles = response.json().get('articles', [])
            
            news = []
            for article in articles:
                news.append({
                    'title': article.get('title', ''),
                    'source': article.get('source', {}).get('name', ''),
                    'url': article.get('url', ''),
                    'published_at': article.get('publishedAt', '')
                })
                
            return news
            
        except Exception as e:
            self.error_occurred.emit(f"Error fetching news: {str(e)}")
            return []
    
    def stop(self):
        self.running = False
        self.wait()

class ModernButton(QPushButton):
    def __init__(self, text, icon=None, parent=None, style='primary'):
        super().__init__(text, parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(42)
        
        # Load styles from a separate file for better organization
        self.load_styles()
        
        self.setStyleSheet(self.styles.get(style, self.styles['primary']))
        if icon:
            self.setIcon(icon)
            self.setIconSize(QSize(16, 16))
    
    def load_styles(self):
        """Load button styles from a dictionary"""
        self.styles = {
            'primary': """
                QPushButton {
                    background: qlineargradient(x1: 0, y1: 0, x2: 1, y2: 0,
                                              stop: 0 #6a11cb, stop: 1 #2575fc);
                    color: white;
                    border: none;
                    border-radius: 6px;
                    padding: 10px 24px;
                    font-weight: 600;
                    font-size: 13px;
                    text-transform: uppercase;
                    letter-spacing: 0.5px;
                    min-width: 120px;
                }
                QPushButton:hover {
                    background: qlineargradient(x1: 0, y1: 0, x2: 1, y2: 0,
                                              stop: 0 #7b2cff, stop: 1 #3a86ff);
                    box-shadow: 0 4px 12px rgba(37, 117, 252, 0.3);
                }
                QPushButton:pressed {
                    background: qlineargradient(x1: 0, y1: 0, x2: 1, y2: 0,
                                              stop: 0 #5a0cb3, stop: 1 #1a5fb4);
                    box-shadow: 0 2px 6px rgba(37, 117, 252, 0.2);
                }
            """,
            'secondary': """
                QPushButton {
                    background: #252538;
                    color: #e0e0e0;
                    border: 1px solid #3a3a4a;
                    border-radius: 6px;
                    padding: 10px 20px;
                    font-weight: 500;
                    font-size: 13px;
                    min-width: 100px;
                }
                QPushButton:hover {
                    background: #2d2d42;
                    border-color: #4a4a5a;
                }
            """,
            'success': """
                QPushButton {
                    background: #00c853;
                    color: white;
                    border: none;
                    border-radius: 6px;
                    padding: 10px 20px;
                    font-weight: 500;
                    font-size: 13px;
                }
                QPushButton:hover {
                    background: #00e676;
                }
            """,
            'danger': """
                QPushButton {
                    background: #ff3d00;
                    color: white;
                    border: none;
                    border-radius: 6px;
                    padding: 10px 20px;
                    font-weight: 500;
                    font-size: 13px;
                }
                QPushButton:hover {
                    background: #ff6e40;
                }
            """
        }

class CardWidget(QFrame):
    def __init__(self, title, value, change="+0.0%", color="#6a11cb", parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        self.setMinimumHeight(140)
        self.setStyleSheet(f"""
            #card {{
                background: #1e1e2d;
                border: 1px solid #2a2a3a;
                border-radius: 12px;
                padding: 16px;
            }}
            #card:hover {{
                border-color: {color};
            }}
        """)
        
        # Store references to update later
        self.value_label = None
        self.change_label = None
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        
        # Title
        title_label = QLabel(title)
        title_label.setStyleSheet("""
            color: #8f8f9b;
            font-size: 12px;
            font-weight: 500;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        """)
        layout.addWidget(title_label)
        
        # Value
        self.value_label = QLabel(str(value))
        self.value_label.setStyleSheet("""
            font-size: 24px;
            font-weight: 700;
            color: #ffffff;
            margin: 5px 0 2px 0;
        """)
        layout.addWidget(self.value_label)
        
        # Change
        self.change_label = QLabel(change)
        change_color = "#4caf50" if str(change).startswith("+") else "#f44336"
        self.change_label.setStyleSheet(f"""
            color: {change_color};
            font-size: 13px;
            font-weight: 600;
            padding: 4px 8px;
            background: {change_color}15;
            border-radius: 4px;
            display: inline-block;
        """)
        layout.addWidget(self.change_label)
        
        layout.addStretch()

class FinancialApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("CryptoPro Trader")
        self.setGeometry(100, 100, 1440, 960)
        self.setMinimumSize(1280, 800)
        
        # Initialize data containers
        self.portfolio_data = []
        self.market_data = []
        self.news_data = []
        self.price_alerts = []
        self.watchlist = ['bitcoin', 'ethereum', 'solana', 'cardano', 'polkadot', 'binancecoin', 'ripple', 'dogecoin', 'avalanche', 'polygon']
        
        # Apply custom dark theme
        self.apply_styles()
        
        # Initialize UI
        self.setup_ui()
        
        # Set window icon
        self.setWindowIcon(QIcon('icon.png'))  # Make sure to add an icon.png file
        
        # Initialize data fetcher
        self.data_fetcher = DataFetcher()
        self.data_fetcher.data_updated.connect(self.update_data)
        self.data_fetcher.error_occurred.connect(self.show_error)
        self.data_fetcher.start()
        
    def update_data(self, data):
        self.portfolio_data = data.get('portfolio', [])
        self.market_data = data.get('market', [])
        self.news_data = data.get('news', [])
        
        # Update UI with new data
        self.populate_portfolio()
        self.update_market_tab()
        self.update_news_tab()
        self.plot_market_data()
        
    def show_error(self, error_msg):
        QMessageBox.warning(self, "API Error", f"Failed to fetch data: {error_msg}")
        
    def closeEvent(self, event):
        # Stop the data fetcher thread when closing the app
        if hasattr(self, 'data_fetcher'):
            self.data_fetcher.stop()
        event.accept()
        
    def apply_styles(self):
        # Set global styles
        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #0f111a;
                color: #e0e0e0;
                font-family: 'Segoe UI', Arial, sans-serif;
            }
            QTabWidget::pane {
                border: 1px solid #252538;
                border-radius: 8px;
                padding: 0px;
                background: #1a1b26;
            }
            QTabBar::tab {
                background: #1a1b26;
                color: #8f8f9b;
                padding: 10px 20px;
                border: none;
                border-bottom: 2px solid transparent;
                font-weight: 500;
                font-size: 13px;
            }
            QTabBar::tab:selected {
                color: #ffffff;
                border-bottom: 2px solid #6a11cb;
                background: #25253840;
            }
            QTabBar::tab:hover:!selected {
                background: #25253880;
            }
            QTableWidget {
                background: transparent;
                border: 1px solid #252538;
                border-radius: 8px;
                gridline-color: #252538;
                outline: 0;
            }
            QTableWidget::item {
                padding: 12px 16px;
                border-bottom: 1px solid #252538;
            }
            QTableWidget::item:selected {
                background: #6a11cb40;
                color: white;
            }
            QHeaderView::section {
                background-color: #1a1b26;
                color: #8f8f9b;
                padding: 12px 16px;
                border: none;
                font-weight: 500;
                font-size: 12px;
                text-transform: uppercase;
                letter-spacing: 0.5px;
            }
            QLineEdit, QComboBox {
                background: #1a1b26;
                border: 1px solid #252538;
                border-radius: 6px;
                padding: 10px 12px;
                color: #e0e0e0;
                font-size: 13px;
                min-height: 20px;
            }
            QLineEdit:focus, QComboBox:focus {
                border: 1px solid #6a11cb;
            }
            QScrollBar:vertical {
                border: none;
                background: #1a1b26;
                width: 8px;
                margin: 0px 0px 0px 0px;
            }
            QScrollBar::handle:vertical {
                background: #252538;
                min-height: 20px;
                border-radius: 4px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)

    def setup_sidebar(self, main_splitter):
        """Create left sidebar with navigation and controls"""
        sidebar = QFrame()
        sidebar.setMaximumWidth(280)
        sidebar.setStyleSheet("""
            QFrame {
                background: #1a1b26;
                border-right: 1px solid #2a2a3a;
            }
        """)
        
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        
        # Logo/Title
        title = QLabel("CryptoPro Trader")
        title.setStyleSheet("""
            font-size: 20px;
            font-weight: 700;
            color: #6a11cb;
            padding: 10px 0;
        """)
        layout.addWidget(title)
        
        # Navigation buttons
        nav_buttons = [
            ("Dashboard", "dashboard"),
            ("Portfolio", "portfolio"),
            ("Market", "market"),
            ("News", "news"),
            ("Settings", "settings")
        ]
        
        for text, action in nav_buttons:
            btn = ModernButton(text, style='secondary')
            btn.clicked.connect(lambda checked, a=action: self.switch_tab(a))
            layout.addWidget(btn)
        
        # Watchlist
        watchlist_label = QLabel("Watchlist")
        watchlist_label.setStyleSheet("""
            font-size: 14px;
            font-weight: 600;
            color: #e0e0e0;
            margin-top: 20px;
        """)
        layout.addWidget(watchlist_label)
        
        # Watchlist items
        for symbol in self.watchlist[:5]:  # Show first 5 items
            item_frame = QFrame()
            item_frame.setStyleSheet("""
                QFrame {
                    background: #252538;
                    border-radius: 6px;
                    padding: 8px;
                    margin: 2px 0;
                }
                QFrame:hover {
                    background: #2a2a3a;
                }
            """)
            item_layout = QHBoxLayout(item_frame)
            item_layout.setContentsMargins(8, 4, 8, 4)
            
            symbol_label = QLabel(symbol.upper())
            symbol_label.setStyleSheet("color: #e0e0e0; font-weight: 500;")
            
            price_label = QLabel("$0.00")
            price_label.setStyleSheet("color: #4caf50; font-size: 12px;")
            
            item_layout.addWidget(symbol_label)
            item_layout.addStretch()
            item_layout.addWidget(price_label)
            
            layout.addWidget(item_frame)
        
        layout.addStretch()
        
        # Add refresh button
        refresh_btn = ModernButton("Refresh Data", style='primary')
        refresh_btn.clicked.connect(self.refresh_data)
        layout.addWidget(refresh_btn)
        
        main_splitter.addWidget(sidebar)
        return sidebar
    
    def switch_tab(self, tab_name):
        """Handle tab switching"""
        self.page_title.setText(tab_name.capitalize())
        # Add tab switching logic here
        pass

    def setup_ui(self):
        # Main widget and layout
        main_widget = QWidget()
        main_layout = QVBoxLayout(main_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # Create main splitter
        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        main_layout.addWidget(main_splitter)
        
        # Left sidebar
        self.setup_sidebar(main_splitter)
        
        # Right content area
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(20, 20, 20, 20)
        content_layout.setSpacing(20)
        
        # Add content to main splitter
        main_splitter.addWidget(content_widget)
        
        # Set stretch factors
        main_splitter.setStretchFactor(0, 1)
        main_splitter.setStretchFactor(1, 5)
        
        # Header with search and user controls
        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 20)
        
        # Page title
        self.page_title = QLabel("Dashboard")
        self.page_title.setStyleSheet("""
            font-size: 24px;
            font-weight: 700;
            color: white;
            margin: 0;
            padding: 0;
        """)
        
        # Search bar
        search_container = QFrame()
        search_layout = QHBoxLayout(search_container)
        search_layout.setContentsMargins(0, 0, 0, 0)
        search_layout.setSpacing(0)
        
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search assets...")
        self.search_input.setStyleSheet("""
            QLineEdit {
                background: #1a1b26;
                border: 1px solid #252538;
                border-radius: 6px 0 0 6px;
                padding: 10px 16px;
                min-width: 300px;
                color: #e0e0e0;
                font-size: 13px;
            }
            QLineEdit:focus {
                border: 1px solid #6a11cb;
                border-right: none;
            }
        """)
        
        search_btn = QPushButton()
        search_btn.setIcon(QIcon('search_icon.png'))  # Add a search icon
        search_btn.setStyleSheet("""
            QPushButton {
                background: #6a11cb;
                border: none;
                border-radius: 0 6px 6px 0;
                padding: 10px 16px;
                min-width: 40px;
            }
            QPushButton:hover {
                background: #7b2cff;
            }
        """)
        
        search_layout.addWidget(self.search_input)
        search_layout.addWidget(search_btn)
        
        # User controls
        controls_layout = QHBoxLayout()
        controls_layout.setSpacing(10)
        
        # Theme toggle
        theme_btn = QPushButton()
        theme_btn.setIcon(QIcon('theme_icon.png'))
        theme_btn.setToolTip("Toggle Theme")
        theme_btn.setStyleSheet("""
            QPushButton {
                background: #1a1b26;
                border: 1px solid #252538;
                border-radius: 6px;
                padding: 8px;
                min-width: 36px;
                min-height: 36px;
            }
            QPushButton:hover {
                background: #252538;
            }
        """)
        
        # Notifications
        notif_btn = QPushButton()
        notif_btn.setIcon(QIcon('notif_icon.png'))
        notif_btn.setToolTip("Notifications")
        notif_btn.setStyleSheet(theme_btn.styleSheet())
        
        # User profile
        profile_btn = QPushButton()
        profile_btn.setIcon(QIcon('profile_icon.png'))
        profile_btn.setToolTip("Account")
        profile_btn.setStyleSheet(theme_btn.styleSheet())
        
        controls_layout.addWidget(theme_btn)
        controls_layout.addWidget(notif_btn)
        controls_layout.addWidget(profile_btn)
        
        # Add widgets to header
        header.addWidget(self.page_title)
        header.addStretch()
        header.addWidget(search_container)
        header.addSpacing(20)
        header.addLayout(controls_layout)
        
        content_layout.addLayout(header)
        
        # Cards row
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(20)
        
        # Add cards
        cards = [
            ("Total Value", "$48,500", "+12.5%", "#6a11cb"),
            ("24h Change", "+$1,250", "+2.6%", "#00b09b"),
            ("Profit/Loss", "$8,420", "+21.0%", "#2575fc"),
            ("Active Trades", "12", "-2", "#ff4b1f")
        ]
        
        for title, value, change, color in cards:
            card = CardWidget(title, value, change, color)
            cards_layout.addWidget(card)
            
        content_layout.addLayout(cards_layout)
        
        # Main content
        content_splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Left panel - Chart
        chart_frame = QFrame()
        chart_frame.setObjectName("chartFrame")
        chart_frame.setStyleSheet("""
            #chartFrame {
                background: #1e1e2d;
                border-radius: 12px;
                border: 1px solid #2a2a3a;
            }
        """)
        chart_layout = QVBoxLayout(chart_frame)
        chart_layout.setContentsMargins(20, 20, 20, 20)
        
        # Chart header
        chart_header = QHBoxLayout()
        chart_title = QLabel("Market Overview")
        chart_title.setStyleSheet("font-size: 18px; font-weight: 600; color: white;")
        
        # Chart controls
        chart_controls = QHBoxLayout()
        for period in ["1H", "4H", "1D", "1W", "1M"]:
            btn = QPushButton(period)
            btn.setCheckable(True)
            btn.setChecked(period == "1D")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setStyleSheet("""
                QPushButton {
                    background: transparent;
                    color: #aaa;
                    border: 1px solid #3a3a4a;
                    border-radius: 6px;
                    padding: 5px 12px;
                    font-size: 12px;
                    margin-left: 5px;
                }
                QPushButton:checked {
                    background: #6a11cb;
                    color: white;
                    border-color: #6a11cb;
                }
            """)
            chart_controls.addWidget(btn)
        
        chart_header.addWidget(chart_title)
        chart_header.addStretch()
        chart_header.addLayout(chart_controls)
        
        chart_layout.addLayout(chart_header)
        
        # Add matplotlib figure
        self.figure = Figure(figsize=(10, 6), dpi=100, facecolor='#1e1e2d')
        self.canvas = FigureCanvas(self.figure)
        chart_layout.addWidget(self.canvas)
        
        # Add sample chart data
        self.plot_sample_data()
        
        # Right panel - Tabs
        right_panel = QTabWidget()
        right_panel.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid #2a2a3a;
                border-radius: 8px;
                background: #1e1e2d;
            }
            QTabBar::tab {
                background: #252538;
                color: #aaa;
                padding: 8px 16px;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                margin-right: 2px;
            }
            QTabBar::tab:selected {
                background: #6a11cb;
                color: white;
            }
            QTabBar::tab:!selected {
                margin-top: 2px;
            }
        """)
        
        # Portfolio Tab
        portfolio_tab = QWidget()
        portfolio_layout = QVBoxLayout(portfolio_tab)
        
        # Portfolio table
        self.portfolio_table = QTableWidget(5, 4)
        self.portfolio_table.setHorizontalHeaderLabels(["Asset", "Amount", "Value", "24h Change"])
        self.portfolio_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.portfolio_table.verticalHeader().setVisible(False)
        self.portfolio_table.setStyleSheet("""
            QTableWidget {
                background: transparent;
                color: white;
                border: none;
                font-size: 13px;
                gridline-color: #2a2a3a;
            }
            QHeaderView::section {
                background: #252538;
                color: #aaa;
                padding: 12px 15px;
                border: none;
                font-weight: 500;
            }
            QTableWidget::item {
                padding: 15px;
                border-bottom: 1px solid #2a2a3a;
            }
            QTableWidget::item:selected {
                background: #6a11cb40;
            }
        """)
        
        # Add sample portfolio data
        self.populate_portfolio()
        portfolio_layout.addWidget(self.portfolio_table)
        
        # News Tab
        news_tab = QWidget()
        news_layout = QVBoxLayout(news_tab)
        
        # Add news items
        news_items = [
            {"title": "Bitcoin Surges Past $50,000", "source": "CoinDesk", "time": "2h ago"},
            {"title": "Ethereum 2.0 Upgrade Nears Completion", "source": "Crypto News", "time": "5h ago"},
            {"title": "Market Analysis: Alt Season Incoming?", "source": "TradingView", "time": "1d ago"}
        ]
        
        for item in news_items:
            news_item = QFrame()
            news_item.setStyleSheet("""
                QFrame {
                    background: #252538;
                    border-radius: 8px;
                    padding: 15px;
                    margin-bottom: 10px;
                }
            """)
            
            news_item_layout = QVBoxLayout(news_item)
            
            title = QLabel(item["title"])
            title.setStyleSheet("font-weight: 600; color: white;")
            
            meta = QLabel(f"{item['source']} • {item['time']}")
            meta.setStyleSheet("color: #aaa; font-size: 12px;")
            
            news_item_layout.addWidget(title)
            news_item_layout.addWidget(meta)
            
            news_layout.addWidget(news_item)
        
        news_layout.addStretch()
        
        # Converter Tab
        converter_tab = QWidget()
        converter_layout = QVBoxLayout(converter_tab)
        
        # Converter form
        form_layout = QFormLayout()
        form_layout.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        
        self.amount_input = QLineEdit()
        self.amount_input.setPlaceholderText("1.00")
        self.amount_input.setStyleSheet("""
            QLineEdit {
                background: #252538;
                color: white;
                border: 1px solid #3a3a4a;
                border-radius: 6px;
                padding: 10px 15px;
            }
        """)
        
        self.from_currency = QComboBox()
        self.to_currency = QComboBox()
        for combo in [self.from_currency, self.to_currency]:
            combo.addItems(["BTC", "ETH", "USD", "EUR", "GBP", "JPY"])
            combo.setStyleSheet("""
                QComboBox {
                    background: #252538;
                    color: white;
                    border: 1px solid #3a3a4a;
                    border-radius: 6px;
                    padding: 8px 15px;
                }
                QComboBox::drop-down {
                    border: none;
                    padding-right: 10px;
                }
            """)
        
        convert_btn = ModernButton("Convert")
        convert_btn.clicked.connect(self.convert_currency)
        
        self.result_label = QLabel("")
        self.result_label.setStyleSheet("font-size: 18px; font-weight: 600; color: white;")
        self.result_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        form_layout.addRow("Amount:", self.amount_input)
        form_layout.addRow("From:", self.from_currency)
        form_layout.addRow("To:", self.to_currency)
        form_layout.addRow(convert_btn)
        form_layout.addRow(self.result_label)
        
        converter_layout.addLayout(form_layout)
        
        # Add tabs
        right_panel.addTab(portfolio_tab, "Portfolio")
        right_panel.addTab(news_tab, "Market News")
        right_panel.addTab(converter_tab, "Currency Converter")
        
        # Add widgets to splitter
        content_splitter.addWidget(chart_frame)
        content_splitter.addWidget(right_panel)
        content_splitter.setSizes([800, 400])
        
        main_layout.addWidget(content_splitter, 1)
        
        # Set the main widget
        self.setCentralWidget(main_widget)
        
        # Apply dark theme - using custom styles instead of apply_stylesheet
        # apply_stylesheet(self, theme='dark_teal.xml')  # Commented out as not available
        
        # Set up data refresh timer
        self.refresh_timer = QTimer()
        self.refresh_timer.timeout.connect(self.refresh_data)
        self.refresh_timer.start(60000)  # Refresh every minute
        
    def plot_market_data(self):
        if not hasattr(self, 'figure') or not self.market_data:
            return
            
        # Clear previous plot
        self.figure.clear()
        
        # Create axis
        ax = self.figure.add_subplot(111)
        
        # Prepare data
        symbols = [item['symbol'] for item in self.market_data]
        prices = [item['price'] for item in self.market_data]
        changes = [item['change_24h'] * 100 for item in self.market_data]  # Convert to percentage
        
        # Create bars
        bars = ax.bar(symbols, prices, color='#6a11cb')
        
        # Color bars based on price change
        for bar, change in zip(bars, changes):
            color = '#4caf50' if change >= 0 else '#f44336'
            bar.set_color(color)
        
        # Style plot
        ax.set_facecolor('#1e1e2d')
        self.figure.patch.set_alpha(0)
        
        # Customize ticks and labels
        ax.tick_params(axis='both', colors='white')
        for spine in ax.spines.values():
            spine.set_edgecolor('#3a3a4a')
        
        # Grid
        ax.grid(True, linestyle='--', alpha=0.2, color='white', axis='y')
        
        # Rotate x-axis labels
        plt.setp(ax.get_xticklabels(), rotation=45, ha='right')
        
        # Add price labels
        for i, v in enumerate(prices):
            ax.text(i, v, f'${v:,.0f}', color='white', ha='center', va='bottom')
        
        # Adjust layout
        self.figure.tight_layout()
        
        # Draw canvas
        self.canvas.draw()
        
    def plot_sample_data(self):
        """Plot sample data for initial display"""
        if not hasattr(self, 'figure'):
            return
            
        # Clear previous plot
        self.figure.clear()
        
        # Create axis
        ax = self.figure.add_subplot(111)
        
        # Sample data
        import datetime
        dates = [datetime.datetime.now() - datetime.timedelta(days=x) for x in range(30, 0, -1)]
        prices = [45000 + (i * 100) + (i % 5 * 500) for i in range(30)]
        
        # Plot line chart
        ax.plot(dates, prices, color='#6a11cb', linewidth=2)
        ax.fill_between(dates, prices, alpha=0.3, color='#6a11cb')
        
        # Style plot
        ax.set_facecolor('#1e1e2d')
        ax.tick_params(colors='white')
        ax.spines['bottom'].set_color('#2a2a3a')
        ax.spines['top'].set_color('#2a2a3a')
        ax.spines['right'].set_color('#2a2a3a')
        ax.spines['left'].set_color('#2a2a3a')
        
        # Format dates
        import matplotlib.dates as mdates
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%m/%d'))
        ax.xaxis.set_major_locator(mdates.DayLocator(interval=5))
        
        # Labels
        ax.set_title('Bitcoin Price (Sample Data)', color='white', fontsize=14, pad=20)
        ax.set_ylabel('Price (USD)', color='white')
        
        # Rotate x-axis labels
        plt.setp(ax.get_xticklabels(), rotation=45, ha='right')
        
        # Adjust layout
        self.figure.tight_layout()
        
        # Draw canvas
        self.canvas.draw()
        
    def update_portfolio_summary(self):
        if not hasattr(self, 'portfolio_data') or not self.portfolio_data:
            return
            
        total_value = sum(item['value'] for item in self.portfolio_data)
        total_change = sum(item['change'] * item['value'] for item in self.portfolio_data) / total_value
        
        # Update cards
        if hasattr(self, 'total_value_card'):
            self.total_value_card.value_label.setText(f"${total_value:,.2f}")
            self.total_value_card.change_label.setText(f"{total_change:+.2f}%")
            
            # Update change color
            color = "#4caf50" if total_change >= 0 else "#f44336"
            self.total_value_card.change_label.setStyleSheet(f"color: {color}; font-size: 13px; font-weight: 500;")
    
    def populate_portfolio(self):
        if not hasattr(self, 'portfolio_table'):
            return
            
        self.portfolio_table.setRowCount(len(self.portfolio_data))
        
        for row, item in enumerate(self.portfolio_data):
            name = QTableWidgetItem(f"{item['name']} ({item['name'][:3].upper()})")
            amount = QTableWidgetItem(f"{item['amount']}")
            value = QTableWidgetItem(f"${item['value']:,.2f}")
            change = QTableWidgetItem(f"{item['change']:+.2f}%")
            
            # Set alignment
            for col, cell in enumerate([name, amount, value, change]):
                cell.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                
            # Set color for change
            color = QColor("#4caf50") if item['change'] >= 0 else QColor("#f44336")
            change.setForeground(color)
            
            # Add to table
            self.portfolio_table.setItem(row, 0, name)
            self.portfolio_table.setItem(row, 1, amount)
            self.portfolio_table.setItem(row, 2, value)
            self.portfolio_table.setItem(row, 3, change)
            
        # Update portfolio summary
        self.update_portfolio_summary()
    
    def convert_currency(self):
        try:
            amount = float(self.amount_input.text() or 1)
            from_curr = self.from_currency.currentText()
            to_curr = self.to_currency.currentText()
            
            # In a real app, you would fetch real-time rates from an API
            conversion_rates = {
                "BTC": {"USD": 50000, "EUR": 45000, "GBP": 38000, "JPY": 5500000, "ETH": 15},
                "ETH": {"USD": 3300, "EUR": 3000, "GBP": 2500, "JPY": 370000, "BTC": 0.067},
                "USD": {"BTC": 0.00002, "ETH": 0.0003, "EUR": 0.9, "GBP": 0.76, "JPY": 110},
                "EUR": {"BTC": 0.000022, "ETH": 0.00033, "USD": 1.11, "GBP": 0.85, "JPY": 122},
                "GBP": {"BTC": 0.000026, "ETH": 0.0004, "USD": 1.31, "EUR": 1.18, "JPY": 145},
                "JPY": {"BTC": 0.00000018, "ETH": 0.0000027, "USD": 0.0091, "EUR": 0.0082, "GBP": 0.0069}
            }
            
            if from_curr == to_curr:
                result = amount
            else:
                result = amount * conversion_rates.get(from_curr, {}).get(to_curr, 1)
            
            self.result_label.setText(f"{amount:.2f} {from_curr} = {result:.2f} {to_curr}")
            
        except ValueError:
            self.result_label.setText("Please enter a valid number")
    
    def update_chart(self, period):
        # Update chart based on selected period
        if hasattr(self, 'data_fetcher'):
            # Force refresh data
            QTimer.singleShot(100, lambda: self.data_fetcher.run())
    
    def refresh_data(self):
        # Manual refresh - use a singleShot timer to safely trigger the refresh
        if hasattr(self, 'data_fetcher'):
            # Clear any existing data to show loading state
            self.portfolio_data = []
            self.market_data = []
            self.news_data = []
            
            # Update UI to show loading state
            if hasattr(self, 'portfolio_table'):
                self.portfolio_table.setRowCount(0)
            if hasattr(self, 'market_table'):
                self.market_table.setRowCount(0)
            
            # Use singleShot to ensure thread safety
            QTimer.singleShot(100, self.data_fetcher.run)
            
    def update_market_tab(self):
        # Update market data tab
        if not hasattr(self, 'market_table') or not self.market_data:
            return
            
        self.market_table.setRowCount(len(self.market_data))
        
        for row, item in enumerate(self.market_data):
            symbol = QTableWidgetItem(item['symbol'])
            price = QTableWidgetItem(f"${item['price']:,.2f}")
            change = QTableWidgetItem(f"{item['change_24h']*100:+.2f}%")
            volume = QTableWidgetItem(f"${item['volume']:,.0f}")
            
            # Set alignment
            for cell in [symbol, price, change, volume]:
                cell.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                
            # Set color for change
            color = QColor("#4caf50") if item['change_24h'] >= 0 else QColor("#f44336")
            change.setForeground(color)
            
            # Add to table
            self.market_table.setItem(row, 0, symbol)
            self.market_table.setItem(row, 1, price)
            self.market_table.setItem(row, 2, change)
            self.market_table.setItem(row, 3, volume)
            
    def update_news_tab(self):
        if not hasattr(self, 'news_scroll') or not self.news_data:
            return
            
        # Clear existing news
        while self.news_scroll.layout().count():
            item = self.news_scroll.layout().takeAt(0)
            if item.widget():
                item.widget().deleteLater()
                
        # Add news items
        for item in self.news_data:
            news_item = QFrame()
            news_item.setStyleSheet("""
                QFrame {
                    background: #252538;
                    border-radius: 8px;
                    padding: 15px;
                    margin-bottom: 10px;
                }
                QLabel#title {
                    color: white;
                    font-weight: 600;
                    font-size: 14px;
                }
                QLabel#meta {
                    color: #aaa;
                    font-size: 12px;
                }
            """)
            
            layout = QVBoxLayout(news_item)
            
            title = QLabel(item['title'])
            title.setObjectName("title")
            title.setWordWrap(True)
            
            meta = QLabel(f"{item['source']} • {item['published_at'][:10]}")
            meta.setObjectName("meta")
            
            layout.addWidget(title)
            layout.addWidget(meta)
            
            self.news_scroll.layout().addWidget(news_item)
            
        self.news_scroll.layout().addStretch()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # Set application style
    app.setStyle('Fusion')
    
    # Set application font
    font = QFont("Segoe UI", 10)
    app.setFont(font)
    
    window = FinancialApp()
    window.show()
    sys.exit(app.exec())
