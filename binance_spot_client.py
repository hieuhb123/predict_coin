"""
Binance Spot Client - Quản lý giao dịch SPOT với Binance
"""
from binance.client import Client
from binance.exceptions import BinanceAPIException
import config
import logging

logger = logging.getLogger(__name__)


class BinanceSpotClient:
    def __init__(self):
        """Khởi tạo Binance Spot client"""
        try:
            self.client = Client(
                config.BINANCE_SPOT_TEST_API_KEY,
                config.BINANCE_SPOT_TEST_API_SECRET,
                testnet=config.TESTNET
            )

            print(config.TESTNET)
            
            if config.TESTNET:
                logger.info("Da ket noi Binance SPOT TESTNET")
            else:
                logger.info("Da ket noi Binance SPOT MAINNET")
            
            # Test connection
            self.client.ping()
            logger.info("Ping Binance Spot thanh cong")
            
        except Exception as e:
            logger.error(f"Loi ket noi Binance Spot: {e}")
            raise

    def get_account_balance(self, asset='USDT'):
        """Lấy số dư tài khoản spot"""
        try:
            balance = self.client.get_asset_balance(asset=asset)
            return {
                'asset': balance['asset'],
                'free': float(balance['free']),
                'locked': float(balance['locked'])
            }
        except BinanceAPIException as e:
            logger.error(f"Loi lay so du spot: {e}")
            return None

    def get_current_price(self, symbol):
        """Lấy giá hiện tại của symbol"""
        try:
            ticker = self.client.get_symbol_ticker(symbol=symbol)
            return float(ticker['price'])
        except BinanceAPIException as e:
            logger.error(f"Loi lay gia {symbol}: {e}")
            return None

    def get_klines(self, symbol, interval='1h', limit=100):
        """
        Lấy dữ liệu nến (candlestick) lịch sử
        interval: 1m, 3m, 5m, 15m, 30m, 1h, 2h, 4h, 6h, 8h, 12h, 1d, 3d, 1w, 1M
        """
        try:
            klines = self.client.get_klines(
                symbol=symbol,
                interval=interval,
                limit=limit
            )
            # Chuyển đổi sang format dễ đọc
            formatted_klines = []
            for k in klines:
                formatted_klines.append({
                    'timestamp': k[0],
                    'open': float(k[1]),
                    'high': float(k[2]),
                    'low': float(k[3]),
                    'close': float(k[4]),
                    'volume': float(k[5])
                })
            return formatted_klines
        except BinanceAPIException as e:
            logger.error(f"Loi lay klines {symbol}: {e}")
            return None

    def place_market_buy_order(self, symbol, quantity):
        """Đặt lệnh mua Market"""
        try:
            order = self.client.order_market_buy(
                symbol=symbol,
                quantity=quantity
            )
            logger.info(f"Da dat lenh MUA SPOT {quantity} {symbol}")
            return order
        except BinanceAPIException as e:
            logger.error(f"Loi dat lenh mua spot: {e}")
            return None

    def place_market_sell_order(self, symbol, quantity):
        """Đặt lệnh bán Market"""
        try:
            order = self.client.order_market_sell(
                symbol=symbol,
                quantity=quantity
            )
            logger.info(f"Da dat lenh BAN SPOT {quantity} {symbol}")
            return order
        except BinanceAPIException as e:
            logger.error(f"Loi dat lenh ban spot: {e}")
            return None

    def place_limit_buy_order(self, symbol, quantity, price):
        """Đặt lệnh mua Limit"""
        try:
            order = self.client.order_limit_buy(
                symbol=symbol,
                quantity=quantity,
                price=str(price)
            )
            logger.info(f"Da dat lenh MUA LIMIT SPOT {quantity} {symbol} @ {price}")
            return order
        except BinanceAPIException as e:
            logger.error(f"Loi dat lenh mua limit spot: {e}")
            return None

    def place_limit_sell_order(self, symbol, quantity, price):
        """Đặt lệnh bán Limit"""
        try:
            order = self.client.order_limit_sell(
                symbol=symbol,
                quantity=quantity,
                price=str(price)
            )
            logger.info(f"Da dat lenh BAN LIMIT SPOT {quantity} {symbol} @ {price}")
            return order
        except BinanceAPIException as e:
            logger.error(f"Loi dat lenh ban limit spot: {e}")
            return None

    def cancel_order(self, symbol, order_id):
        """Hủy lệnh"""
        try:
            result = self.client.cancel_order(
                symbol=symbol,
                orderId=order_id
            )
            logger.info(f"Da huy lenh spot {order_id}")
            return result
        except BinanceAPIException as e:
            logger.error(f"Loi huy lenh spot: {e}")
            return None

    def get_open_orders(self, symbol):
        """Lấy danh sách lệnh đang mở"""
        try:
            orders = self.client.get_open_orders(symbol=symbol)
            return orders
        except BinanceAPIException as e:
            logger.error(f"Loi lay open orders spot: {e}")
            return None

    def get_all_orders(self, symbol, limit=10):
        """Lấy lịch sử tất cả lệnh"""
        try:
            orders = self.client.get_all_orders(symbol=symbol, limit=limit)
            return orders
        except BinanceAPIException as e:
            logger.error(f"Loi lay all orders spot: {e}")
            return None
