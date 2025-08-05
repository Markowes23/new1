"""
Advanced News Sentiment Analysis Module
Real-time news analysis with sentiment scoring for market prediction
"""

import requests
import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import pandas as pd
import numpy as np
from dataclasses import dataclass
import asyncio
import aiohttp
from bs4 import BeautifulSoup
import re

# Sentiment Analysis
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from textblob import TextBlob
import nltk
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
from nltk.stem import WordNetLemmatizer

# Machine Learning
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split

# Download required NLTK data
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt')

try:
    nltk.data.find('corpora/stopwords')
except LookupError:
    nltk.download('stopwords')

try:
    nltk.data.find('corpora/wordnet')
except LookupError:
    nltk.download('wordnet')

@dataclass
class NewsArticle:
    """Data class for news articles"""
    title: str
    content: str
    source: str
    published_at: datetime
    url: str
    sentiment_score: float = 0.0
    relevance_score: float = 0.0
    keywords: List[str] = None
    category: str = ""

class NewsDataProvider:
    """Base class for news data providers"""
    
    def __init__(self, api_key: str = None):
        self.api_key = api_key
        self.session = requests.Session()
    
    async def fetch_news(self, query: str, days: int = 7) -> List[NewsArticle]:
        """Fetch news articles"""
        raise NotImplementedError

class NewsAPIProvider(NewsDataProvider):
    """NewsAPI.org provider"""
    
    def __init__(self, api_key: str):
        super().__init__(api_key)
        self.base_url = "https://newsapi.org/v2"
    
    async def fetch_news(self, query: str, days: int = 7) -> List[NewsArticle]:
        """Fetch news from NewsAPI"""
        if not self.api_key:
            return []
        
        from_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
        
        params = {
            'q': query,
            'from': from_date,
            'sortBy': 'relevancy',
            'language': 'en',
            'pageSize': 100,
            'apiKey': self.api_key
        }
        
        try:
            response = self.session.get(f"{self.base_url}/everything", params=params)
            response.raise_for_status()
            data = response.json()
            
            articles = []
            for article_data in data.get('articles', []):
                if article_data['title'] and article_data['description']:
                    article = NewsArticle(
                        title=article_data['title'],
                        content=article_data['description'] or "",
                        source=article_data['source']['name'],
                        published_at=datetime.fromisoformat(
                            article_data['publishedAt'].replace('Z', '+00:00')
                        ),
                        url=article_data['url']
                    )
                    articles.append(article)
            
            return articles
            
        except Exception as e:
            print(f"Error fetching news from NewsAPI: {e}")
            return []

class RedditProvider(NewsDataProvider):
    """Reddit provider for social sentiment"""
    
    def __init__(self):
        super().__init__()
        self.base_url = "https://www.reddit.com/r"
    
    async def fetch_news(self, query: str, days: int = 7) -> List[NewsArticle]:
        """Fetch posts from Reddit"""
        subreddits = ['cryptocurrency', 'Bitcoin', 'ethereum', 'investing', 'stocks']
        articles = []
        
        for subreddit in subreddits:
            try:
                url = f"{self.base_url}/{subreddit}/hot.json?limit=50"
                response = self.session.get(url, headers={'User-Agent': 'FinancialApp/1.0'})
                response.raise_for_status()
                data = response.json()
                
                for post in data['data']['children']:
                    post_data = post['data']
                    
                    # Filter by query relevance
                    if query.lower() in post_data['title'].lower() or query.lower() in post_data.get('selftext', '').lower():
                        article = NewsArticle(
                            title=post_data['title'],
                            content=post_data.get('selftext', '')[:500],  # Limit content
                            source=f"r/{subreddit}",
                            published_at=datetime.fromtimestamp(post_data['created_utc']),
                            url=f"https://reddit.com{post_data['permalink']}",
                            category='social'
                        )
                        articles.append(article)
                
                time.sleep(0.5)  # Rate limiting
                
            except Exception as e:
                print(f"Error fetching from Reddit r/{subreddit}: {e}")
                continue
        
        return articles

class TwitterProvider(NewsDataProvider):
    """Twitter provider for social sentiment (requires Twitter API v2)"""
    
    def __init__(self, bearer_token: str):
        super().__init__()
        self.bearer_token = bearer_token
        self.base_url = "https://api.twitter.com/2"
    
    async def fetch_news(self, query: str, days: int = 7) -> List[NewsArticle]:
        """Fetch tweets"""
        if not self.bearer_token:
            return []
        
        headers = {'Authorization': f'Bearer {self.bearer_token}'}
        
        params = {
            'query': f'{query} -is:retweet lang:en',
            'max_results': 100,
            'tweet.fields': 'created_at,public_metrics,context_annotations',
            'start_time': (datetime.now() - timedelta(days=days)).isoformat()
        }
        
        try:
            response = self.session.get(
                f"{self.base_url}/tweets/search/recent",
                headers=headers,
                params=params
            )
            response.raise_for_status()
            data = response.json()
            
            articles = []
            for tweet in data.get('data', []):
                article = NewsArticle(
                    title=tweet['text'][:100] + "..." if len(tweet['text']) > 100 else tweet['text'],
                    content=tweet['text'],
                    source="Twitter",
                    published_at=datetime.fromisoformat(tweet['created_at'].replace('Z', '+00:00')),
                    url=f"https://twitter.com/i/status/{tweet['id']}",
                    category='social'
                )
                articles.append(article)
            
            return articles
            
        except Exception as e:
            print(f"Error fetching from Twitter: {e}")
            return []

class SentimentAnalyzer:
    """Advanced sentiment analysis engine"""
    
    def __init__(self):
        self.vader_analyzer = SentimentIntensityAnalyzer()
        self.lemmatizer = WordNetLemmatizer()
        self.stop_words = set(stopwords.words('english'))
        
        # Financial keywords for relevance scoring
        self.financial_keywords = {
            'bullish': ['bull', 'bullish', 'buy', 'long', 'pump', 'moon', 'rise', 'up', 'gain', 'profit'],
            'bearish': ['bear', 'bearish', 'sell', 'short', 'dump', 'crash', 'fall', 'down', 'loss', 'drop'],
            'neutral': ['hold', 'stable', 'sideways', 'consolidate', 'range', 'flat']
        }
        
        # Initialize ML classifier
        self.ml_classifier = None
        self.vectorizer = None
    
    def preprocess_text(self, text: str) -> str:
        """Preprocess text for analysis"""
        # Convert to lowercase
        text = text.lower()
        
        # Remove URLs
        text = re.sub(r'http\S+|www\S+|https\S+', '', text, flags=re.MULTILINE)
        
        # Remove special characters and digits
        text = re.sub(r'[^a-zA-Z\s]', '', text)
        
        # Tokenize
        tokens = word_tokenize(text)
        
        # Remove stopwords and lemmatize
        tokens = [self.lemmatizer.lemmatize(token) for token in tokens 
                 if token not in self.stop_words and len(token) > 2]
        
        return ' '.join(tokens)
    
    def calculate_sentiment_score(self, text: str) -> Dict:
        """Calculate comprehensive sentiment score"""
        # VADER sentiment
        vader_scores = self.vader_analyzer.polarity_scores(text)
        
        # TextBlob sentiment
        blob = TextBlob(text)
        textblob_polarity = blob.sentiment.polarity
        textblob_subjectivity = blob.sentiment.subjectivity
        
        # Financial keyword analysis
        processed_text = self.preprocess_text(text)
        words = processed_text.split()
        
        bullish_count = sum(1 for word in words if word in self.financial_keywords['bullish'])
        bearish_count = sum(1 for word in words if word in self.financial_keywords['bearish'])
        neutral_count = sum(1 for word in words if word in self.financial_keywords['neutral'])
        
        total_financial_words = bullish_count + bearish_count + neutral_count
        
        if total_financial_words > 0:
            financial_sentiment = (bullish_count - bearish_count) / total_financial_words
        else:
            financial_sentiment = 0.0
        
        # Combine scores
        combined_sentiment = (
            vader_scores['compound'] * 0.4 +
            textblob_polarity * 0.4 +
            financial_sentiment * 0.2
        )
        
        return {
            'compound': combined_sentiment,
            'vader': vader_scores,
            'textblob': {'polarity': textblob_polarity, 'subjectivity': textblob_subjectivity},
            'financial': financial_sentiment,
            'relevance': min(total_financial_words / 10.0, 1.0)  # Normalize to 0-1
        }
    
    def analyze_articles(self, articles: List[NewsArticle]) -> List[NewsArticle]:
        """Analyze sentiment for all articles"""
        analyzed_articles = []
        
        for article in articles:
            # Combine title and content for analysis
            full_text = f"{article.title} {article.content}"
            
            # Calculate sentiment
            sentiment_data = self.calculate_sentiment_score(full_text)
            
            # Update article
            article.sentiment_score = sentiment_data['compound']
            article.relevance_score = sentiment_data['relevance']
            article.keywords = self.extract_keywords(full_text)
            
            analyzed_articles.append(article)
        
        return analyzed_articles
    
    def extract_keywords(self, text: str, max_keywords: int = 10) -> List[str]:
        """Extract relevant keywords from text"""
        processed_text = self.preprocess_text(text)
        words = processed_text.split()
        
        # Simple frequency-based keyword extraction
        word_freq = {}
        for word in words:
            if len(word) > 3:  # Only consider words longer than 3 characters
                word_freq[word] = word_freq.get(word, 0) + 1
        
        # Sort by frequency and return top keywords
        sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
        return [word for word, freq in sorted_words[:max_keywords]]
    
    def get_market_sentiment(self, articles: List[NewsArticle], symbol: str = None) -> Dict:
        """Calculate overall market sentiment"""
        if not articles:
            return {
                'overall_sentiment': 0.0,
                'sentiment_distribution': {'positive': 0, 'neutral': 0, 'negative': 0},
                'confidence': 0.0,
                'article_count': 0,
                'trending_keywords': []
            }
        
        # Filter articles by relevance if symbol is provided
        if symbol:
            relevant_articles = [
                article for article in articles 
                if symbol.lower() in article.title.lower() or 
                   symbol.lower() in article.content.lower() or
                   article.relevance_score > 0.3
            ]
        else:
            relevant_articles = articles
        
        if not relevant_articles:
            relevant_articles = articles  # Fallback to all articles
        
        # Calculate sentiment distribution
        sentiments = [article.sentiment_score for article in relevant_articles]
        positive_count = len([s for s in sentiments if s > 0.1])
        negative_count = len([s for s in sentiments if s < -0.1])
        neutral_count = len(sentiments) - positive_count - negative_count
        
        # Overall sentiment (weighted by relevance)
        if relevant_articles:
            weights = [max(article.relevance_score, 0.1) for article in relevant_articles]
            overall_sentiment = np.average(sentiments, weights=weights)
        else:
            overall_sentiment = 0.0
        
        # Confidence based on article count and relevance
        confidence = min(len(relevant_articles) / 50.0, 1.0)  # Max confidence at 50+ articles
        avg_relevance = np.mean([article.relevance_score for article in relevant_articles])
        confidence *= avg_relevance
        
        # Extract trending keywords
        all_keywords = []
        for article in relevant_articles:
            if article.keywords:
                all_keywords.extend(article.keywords)
        
        keyword_freq = {}
        for keyword in all_keywords:
            keyword_freq[keyword] = keyword_freq.get(keyword, 0) + 1
        
        trending_keywords = sorted(keyword_freq.items(), key=lambda x: x[1], reverse=True)[:10]
        
        return {
            'overall_sentiment': overall_sentiment,
            'sentiment_distribution': {
                'positive': positive_count,
                'neutral': neutral_count,
                'negative': negative_count
            },
            'confidence': confidence,
            'article_count': len(relevant_articles),
            'trending_keywords': [keyword for keyword, count in trending_keywords],
            'sentiment_trend': self.calculate_sentiment_trend(relevant_articles)
        }
    
    def calculate_sentiment_trend(self, articles: List[NewsArticle]) -> List[Dict]:
        """Calculate sentiment trend over time"""
        if not articles:
            return []
        
        # Sort articles by date
        sorted_articles = sorted(articles, key=lambda x: x.published_at)
        
        # Group by day
        daily_sentiment = {}
        for article in sorted_articles:
            date_key = article.published_at.date()
            if date_key not in daily_sentiment:
                daily_sentiment[date_key] = []
            daily_sentiment[date_key].append(article.sentiment_score)
        
        # Calculate daily averages
        trend_data = []
        for date, sentiments in sorted(daily_sentiment.items()):
            avg_sentiment = np.mean(sentiments)
            trend_data.append({
                'date': date,
                'sentiment': avg_sentiment,
                'article_count': len(sentiments)
            })
        
        return trend_data

class NewsAggregator:
    """Main news aggregation and analysis engine"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.providers = []
        self.sentiment_analyzer = SentimentAnalyzer()
        
        # Initialize providers based on config
        if config.get('newsapi_key'):
            self.providers.append(NewsAPIProvider(config['newsapi_key']))
        
        if config.get('twitter_bearer_token'):
            self.providers.append(TwitterProvider(config['twitter_bearer_token']))
        
        # Always add Reddit (no API key required)
        self.providers.append(RedditProvider())
    
    async def fetch_all_news(self, symbols: List[str], days: int = 7) -> Dict[str, List[NewsArticle]]:
        """Fetch news for all symbols from all providers"""
        all_news = {}
        
        for symbol in symbols:
            symbol_news = []
            
            # Create search queries
            queries = [
                symbol,
                f"{symbol} cryptocurrency" if symbol in ['BTC', 'ETH', 'SOL'] else f"{symbol} stock",
                f"{symbol} price",
                f"{symbol} market"
            ]
            
            for provider in self.providers:
                for query in queries:
                    try:
                        news_articles = await provider.fetch_news(query, days)
                        symbol_news.extend(news_articles)
                    except Exception as e:
                        print(f"Error fetching news from {provider.__class__.__name__}: {e}")
            
            # Remove duplicates based on title similarity
            unique_articles = self.remove_duplicates(symbol_news)
            
            # Analyze sentiment
            analyzed_articles = self.sentiment_analyzer.analyze_articles(unique_articles)
            
            all_news[symbol] = analyzed_articles
        
        return all_news
    
    def remove_duplicates(self, articles: List[NewsArticle]) -> List[NewsArticle]:
        """Remove duplicate articles based on title similarity"""
        if not articles:
            return []
        
        unique_articles = []
        seen_titles = set()
        
        for article in articles:
            # Simple deduplication based on title
            title_words = set(article.title.lower().split())
            
            is_duplicate = False
            for seen_title in seen_titles:
                seen_words = set(seen_title.split())
                
                # Check for significant overlap
                overlap = len(title_words.intersection(seen_words))
                if overlap > len(title_words) * 0.7:  # 70% overlap threshold
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                unique_articles.append(article)
                seen_titles.add(article.title.lower())
        
        return unique_articles
    
    def get_sentiment_summary(self, symbol: str, articles: List[NewsArticle]) -> Dict:
        """Get comprehensive sentiment summary for a symbol"""
        return self.sentiment_analyzer.get_market_sentiment(articles, symbol)
    
    def generate_news_report(self, all_news: Dict[str, List[NewsArticle]]) -> Dict:
        """Generate comprehensive news report"""
        report = {
            'timestamp': datetime.now(),
            'symbols': {},
            'overall_market_sentiment': 0.0,
            'top_stories': [],
            'trending_keywords': []
        }
        
        all_sentiments = []
        all_articles = []
        
        for symbol, articles in all_news.items():
            sentiment_summary = self.get_sentiment_summary(symbol, articles)
            report['symbols'][symbol] = sentiment_summary
            
            if sentiment_summary['overall_sentiment'] != 0:
                all_sentiments.append(sentiment_summary['overall_sentiment'])
            
            all_articles.extend(articles)
        
        # Calculate overall market sentiment
        if all_sentiments:
            report['overall_market_sentiment'] = np.mean(all_sentiments)
        
        # Get top stories (highest relevance and recent)
        sorted_articles = sorted(
            all_articles,
            key=lambda x: (x.relevance_score, x.published_at),
            reverse=True
        )
        report['top_stories'] = sorted_articles[:20]
        
        # Get trending keywords across all articles
        all_keywords = []
        for articles in all_news.values():
            for article in articles:
                if article.keywords:
                    all_keywords.extend(article.keywords)
        
        keyword_freq = {}
        for keyword in all_keywords:
            keyword_freq[keyword] = keyword_freq.get(keyword, 0) + 1
        
        trending_keywords = sorted(keyword_freq.items(), key=lambda x: x[1], reverse=True)[:15]
        report['trending_keywords'] = [keyword for keyword, count in trending_keywords]
        
        return report

# Example usage and testing
async def main():
    """Example usage of the news sentiment analysis system"""
    
    # Configuration
    config = {
        'newsapi_key': None,  # Add your NewsAPI key here
        'twitter_bearer_token': None,  # Add your Twitter bearer token here
    }
    
    # Initialize aggregator
    aggregator = NewsAggregator(config)
    
    # Fetch news for crypto symbols
    symbols = ['BTC', 'ETH', 'SOL']
    news_data = await aggregator.fetch_all_news(symbols, days=3)
    
    # Generate report
    report = aggregator.generate_news_report(news_data)
    
    print(f"Overall Market Sentiment: {report['overall_market_sentiment']:.3f}")
    print(f"Trending Keywords: {', '.join(report['trending_keywords'][:10])}")
    
    for symbol, sentiment_data in report['symbols'].items():
        print(f"\n{symbol}:")
        print(f"  Sentiment: {sentiment_data['overall_sentiment']:.3f}")
        print(f"  Confidence: {sentiment_data['confidence']:.3f}")
        print(f"  Articles: {sentiment_data['article_count']}")

if __name__ == "__main__":
    asyncio.run(main())
