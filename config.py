"""
Cấu hình cho Binance Trading Bot
"""
import os
from dotenv import load_dotenv

# Load biến môi trường từ file .env
load_dotenv()

# API Keys
BINANCE_API_KEY = os.getenv('BINANCE_API_KEY', '')
BINANCE_API_SECRET = os.getenv('BINANCE_API_SECRET', '')

BINANCE_FUTURE_TEST_API_KEY = os.getenv('BINANCE_FUTURE_TEST_API_KEY', '')
BINANCE_FUTURE_TEST_API_SECRET = os.getenv('BINANCE_FUTURE_TEST_API_SECRET', '')

BINANCE_SPOT_TEST_API_KEY = os.getenv('BINANCE_SPOT_TEST_API_KEY', '')
BINANCE_SPOT_TEST_API_SECRET = os.getenv('BINANCE_SPOT_TEST_API_SECRET', '')

# Testnet hoặc Mainnet
TESTNET = os.getenv('TESTNET', 'True').lower() == 'true'

# Cấu hình giao dịch
SYMBOL = os.getenv('SYMBOL', 'BTCUSDT')
TRADE_QUANTITY = float(os.getenv('TRADE_QUANTITY', '0.001'))
STOP_LOSS_PERCENTAGE = float(os.getenv('STOP_LOSS_PERCENTAGE', '2.0'))
TAKE_PROFIT_PERCENTAGE = float(os.getenv('TAKE_PROFIT_PERCENTAGE', '3.0'))

# Cấu hình chiến lược
RSI_PERIOD = 14
RSI_OVERSOLD = 30
RSI_OVERBOUGHT = 70
MA_SHORT_PERIOD = 10
MA_LONG_PERIOD = 30

# Binance API URLs
TESTNET_URL = 'https://testnet.binance.vision/api'
MAINNET_URL = 'https://api.binance.com/api'

API_URL = TESTNET_URL if TESTNET else MAINNET_URL

# Futures support (set FUTURES=True in .env to enable futures mode)
# Note: Futures use the python-binance futures endpoints (client.futures_...)
FUTURES = os.getenv('FUTURES', 'False').lower() == 'true'

# If you need a separate testnet URL for futures, set FUTURES_TESTNET_URL in .env
# e.g. https://testnet.binancefuture.com
FUTURES_TESTNET_URL = os.getenv('FUTURES_TESTNET_URL', '')
