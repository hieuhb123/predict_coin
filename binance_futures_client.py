"""
Binance Futures Client - Quản lý giao dịch FUTURES với Binance
"""
from binance.client import Client
from binance.exceptions import BinanceAPIException
import config
import logging
import requests

logger = logging.getLogger(__name__)


class BinanceFuturesClient:
    def __init__(self):
        """Khởi tạo Binance Futures client"""
        try:
            self.client = Client(
                config.BINANCE_FUTURE_TEST_API_KEY,
                config.BINANCE_FUTURE_TEST_API_SECRET,
                testnet=config.TESTNET
            )
            
            # Nếu dùng testnet futures và có URL riêng
            if config.TESTNET and config.FUTURES_TESTNET_URL:
                self.client.FUTURES_URL = config.FUTURES_TESTNET_URL
                logger.info(f"Su dung Futures Testnet URL: {config.FUTURES_TESTNET_URL}")
            
            if config.TESTNET:
                logger.info("Da ket noi Binance FUTURES TESTNET")
            else:
                logger.info("Da ket noi Binance FUTURES MAINNET")
            
            # Test connection
            self.client.ping()
            logger.info("Ping Binance Futures thanh cong")
            
        except Exception as e:
            logger.error(f"Loi ket noi Binance Futures: {e}")
            raise

    def get_futures_balance(self, asset='USDT'):
        """Lấy số dư tài khoản futures (USDT-M)"""
        try:
            balances = self.client.futures_account_balance()
            for b in balances:
                if b['asset'] == asset:
                    return {
                        'asset': b['asset'],
                        'balance': float(b.get('balance', 0)),
                        'available': float(b.get('availableBalance', 0)),
                        'crossWalletBalance': float(b.get('crossWalletBalance', 0))
                    }
            return None
        except BinanceAPIException as e:
            logger.error(f"Loi lay so du futures: {e}")
            return None

    def get_futures_account(self):
        """Lấy toàn bộ thông tin tài khoản futures"""
        try:
            account = self.client.futures_account()
            return account
        except BinanceAPIException as e:
            logger.error(f"Loi lay account futures: {e}")
            return None

    def get_futures_position(self, symbol=None):
        """Lấy thông tin vị thế futures cho symbol"""
        try:
            if symbol:
                positions = self.client.futures_position_information(symbol=symbol)
            else:
                positions = self.client.futures_position_information()
            return positions
        except BinanceAPIException as e:
            logger.error(f"Loi lay futures position: {e}")
            return None

    def get_current_price(self, symbol):
        """Lấy giá hiện tại của symbol futures"""
        try:
            ticker = self.client.futures_symbol_ticker(symbol=symbol)
            return float(ticker['price'])
        except BinanceAPIException as e:
            logger.error(f"Loi lay gia futures {symbol}: {e}")
            return None

    def get_klines(self, symbol, interval='1h', limit=100):
        """
        Lấy dữ liệu nến (candlestick) lịch sử futures
        interval: 1s, 1m, 3m, 5m, 15m, 30m, 1h, 2h, 4h, 6h, 8h, 12h, 1d, 3d, 1w, 1M
        """
        try:
            if interval == '1s':
                klines = requests.get(f"https://demo.binance.com/bapi/demotrading/fapi/v1/continuousKlines?interval=1s&limit={limit}&pair={symbol}&contractType=PERPETUAL").json()
            else:
                klines = self.client.futures_klines(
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
            logger.error(f"Loi lay klines futures {symbol}: {e}")
            return None

    def set_leverage(self, symbol, leverage):
        """Đặt đòn bẩy cho symbol"""
        try:
            result = self.client.futures_change_leverage(
                symbol=symbol,
                leverage=leverage
            )
            logger.info(f"Da dat leverage {leverage}x cho {symbol}")
            return result
        except BinanceAPIException as e:
            logger.error(f"Loi dat leverage: {e}")
            return None

    def set_margin_type(self, symbol, margin_type='CROSSED'):
        """
        Đặt loại margin
        margin_type: 'ISOLATED' hoặc 'CROSSED'
        """
        try:
            result = self.client.futures_change_margin_type(
                symbol=symbol,
                marginType=margin_type
            )
            logger.info(f"Da dat margin type {margin_type} cho {symbol}")
            return result
        except BinanceAPIException as e:
            logger.error(f"Loi dat margin type: {e}")
            return None

    def place_market_order(self, symbol, side, quantity, reduceOnly=False, positionSide='BOTH'):
        """
        Đặt lệnh market futures
        side: 'BUY' hoặc 'SELL'
        positionSide: 'BOTH' (One-way), 'LONG', 'SHORT' (Hedge mode)
        """
        try:
            order = self.client.futures_create_order(
                symbol=symbol,
                side=side,
                type='MARKET',
                quantity=quantity,
                reduceOnly=reduceOnly,
                positionSide=positionSide
            )
            logger.info(f"Futures MARKET order: {side} {quantity} {symbol}")
            return order
        except BinanceAPIException as e:
            logger.error(f"Loi dat futures market order: {e}")
            return None

    def place_limit_order(self, symbol, side, quantity, price, timeInForce='GTC', reduceOnly=False, positionSide='BOTH'):
        """
        Đặt lệnh limit futures
        timeInForce: 'GTC' (Good Till Cancel), 'IOC', 'FOK'
        """
        try:
            order = self.client.futures_create_order(
                symbol=symbol,
                side=side,
                type='LIMIT',
                quantity=quantity,
                price=str(price),
                timeInForce=timeInForce,
                reduceOnly=reduceOnly,
                positionSide=positionSide
            )
            logger.info(f"Futures LIMIT order: {side} {quantity} {symbol} @ {price}")
            return order
        except BinanceAPIException as e:
            logger.error(f"Loi dat futures limit order: {e}")
            return None

    def place_stop_loss(self, symbol, side, quantity, stopPrice, price=None):
        """Đặt lệnh stop loss"""
        try:
            params = {
                'symbol': symbol,
                'side': side,
                'type': 'STOP_MARKET' if price is None else 'STOP',
                'quantity': quantity,
                'stopPrice': str(stopPrice),
                'reduceOnly': True
            }
            if price:
                params['price'] = str(price)
            
            order = self.client.futures_create_order(**params)
            logger.info(f"Stop Loss: {side} {quantity} {symbol} @ {stopPrice}")
            return order
        except BinanceAPIException as e:
            logger.error(f"Loi dat stop loss: {e}")
            return None

    def place_take_profit(self, symbol, side, quantity, stopPrice, price=None):
        """Đặt lệnh take profit"""
        try:
            params = {
                'symbol': symbol,
                'side': side,
                'type': 'TAKE_PROFIT_MARKET' if price is None else 'TAKE_PROFIT',
                'quantity': quantity,
                'stopPrice': str(stopPrice),
                'reduceOnly': True
            }
            if price:
                params['price'] = str(price)
            
            order = self.client.futures_create_order(**params)
            logger.info(f"Take Profit: {side} {quantity} {symbol} @ {stopPrice}")
            return order
        except BinanceAPIException as e:
            logger.error(f"Loi dat take profit: {e}")
            return None

    def close_position(self, symbol):
        """Đóng vị thế mở futures cho symbol bằng lệnh reduce-only market"""
        try:
            positions = self.get_futures_position(symbol)
            if not positions:
                logger.info(f"Khong co vi the futures cho {symbol}")
                return None

            # Tìm vị thế có positionAmt != 0
            for p in positions:
                pos_amt = float(p.get('positionAmt', 0))
                if pos_amt == 0:
                    continue
                
                # Nếu positive => LONG position (đóng bằng SELL), negative => SHORT (đóng bằng BUY)
                if pos_amt > 0:
                    side = 'SELL'
                    qty = pos_amt
                else:
                    side = 'BUY'
                    qty = abs(pos_amt)

                # Đặt lệnh market reduceOnly để đóng vị thế
                order = self.place_market_order(
                    symbol=symbol,
                    side=side,
                    quantity=qty,
                    reduceOnly=True
                )
                
                if order:
                    logger.info(f"Da dong vi the futures {symbol}: {side} {qty}")
                    return order
            
            logger.info(f"Khong co vi the can dong cho {symbol}")
            return None
        except Exception as e:
            logger.error(f"Loi dong vi the futures: {e}")
            return None

    def cancel_order(self, symbol, order_id):
        """Hủy lệnh futures"""
        try:
            result = self.client.futures_cancel_order(
                symbol=symbol,
                orderId=order_id
            )
            logger.info(f"Da huy lenh futures {order_id}")
            return result
        except BinanceAPIException as e:
            logger.error(f"Loi huy lenh futures: {e}")
            return None

    def cancel_all_orders(self, symbol):
        """Hủy tất cả lệnh đang mở của symbol"""
        try:
            result = self.client.futures_cancel_all_open_orders(symbol=symbol)
            logger.info(f"Da huy tat ca lenh cua {symbol}")
            return result
        except BinanceAPIException as e:
            logger.error(f"Loi huy tat ca lenh: {e}")
            return None

    def get_open_orders(self, symbol=None):
        """Lấy danh sách lệnh đang mở"""
        try:
            if symbol:
                orders = self.client.futures_get_open_orders(symbol=symbol)
            else:
                orders = self.client.futures_get_open_orders()
            return orders
        except BinanceAPIException as e:
            logger.error(f"Loi lay open orders futures: {e}")
            return None

    def get_all_orders(self, symbol, limit=10):
        """Lấy lịch sử tất cả lệnh"""
        try:
            orders = self.client.futures_get_all_orders(symbol=symbol, limit=limit)
            return orders
        except BinanceAPIException as e:
            logger.error(f"Loi lay all orders futures: {e}")
            return None

    def place_sl_tp_orders(self, symbol, side, quantity, stop_loss_price, take_profit_price):
        """
        Đặt cả Stop Loss và Take Profit cùng lúc
        Trả về dict chứa cả 2 order IDs để có thể hủy sau
        
        side: 'BUY' hoặc 'SELL' - hướng đóng lệnh (ngược với vị thế hiện tại)
        - Nếu đang LONG: side='SELL' để đóng
        - Nếu đang SHORT: side='BUY' để đóng
        """
        try:
            # Đặt Stop Loss
            sl_order = self.place_stop_loss(
                symbol=symbol,
                side=side,
                quantity=quantity,
                stopPrice=stop_loss_price
            )
            
            if not sl_order:
                logger.error("Khong dat duoc Stop Loss")
                return None
            
            # Đặt Take Profit
            tp_order = self.place_take_profit(
                symbol=symbol,
                side=side,
                quantity=quantity,
                stopPrice=take_profit_price
            )
            
            if not tp_order:
                logger.error("Khong dat duoc Take Profit, huy Stop Loss")
                # Hủy Stop Loss nếu Take Profit thất bại
                self.cancel_order(symbol, sl_order['orderId'])
                return None
            
            result = {
                'stop_loss_order_id': sl_order['orderId'],
                'take_profit_order_id': tp_order['orderId'],
                'symbol': symbol,
                'side': side,
                'quantity': quantity
            }
            
            logger.info(f"Da dat SL/TP cho {symbol}: SL={stop_loss_price}, TP={take_profit_price}")
            return result
            
        except Exception as e:
            logger.error(f"Loi dat SL/TP: {e}")
            return None

    def check_and_cancel_opposite_orders(self, symbol, sl_tp_pair):
        """
        Kiểm tra trạng thái của cặp SL/TP và tự động hủy lệnh còn lại nếu một lệnh đã được fill
        Gọi hàm này định kỳ để theo dõi
        
        Returns: 'sl_filled', 'tp_filled', 'both_open', 'both_closed', hoặc None
        """
        try:
            if not sl_tp_pair:
                logger.debug("Khong co sl_tp_pair")
                return None
            
            sl_id = sl_tp_pair.get('stop_loss_order_id')
            tp_id = sl_tp_pair.get('take_profit_order_id')
            
            logger.info(f"Kiem tra SL/TP: SL_ID={sl_id}, TP_ID={tp_id}")
            
            # Lấy danh sách lệnh đang mở
            open_orders = self.get_open_orders(symbol)
            if open_orders is None:
                logger.warning("Khong lay duoc open orders")
                return None
            
            order_sl = next((order for order in open_orders if order['orderId'] == sl_id), None)
            order_tp = next((order for order in open_orders if order['orderId'] == tp_id), None)
            
            if order_sl['status'] == 'NEW' and order_tp['status'] == 'NEW':
                logger.debug("Ca SL va TP deu con mo")
                return 'both_open'
            
            # Nếu SL không còn mở (đã fill) => hủy TP
            if order_sl['status'] == 'FILLED' and order_tp['status'] == 'NEW':
                logger.warning(f"!!! Stop Loss da FILLED, dang huy Take Profit (ID: {tp_id})")
                result = self.cancel_order(symbol, tp_id)
                if result:
                    logger.info(f"Da huy thanh cong Take Profit")
                return 'sl_filled'
            
            # Nếu TP không còn mở (đã fill) => hủy SL
            if  order_sl['status'] == 'NEW' and order_tp['status'] == 'FILLED':
                logger.warning(f"!!! Take Profit da FILLED, dang huy Stop Loss (ID: {sl_id})")
                result = self.cancel_order(symbol, sl_id)
                if result:
                    logger.info(f"Da huy thanh cong Stop Loss")
                return 'tp_filled'
            
            # Cả hai đều không còn mở
            logger.info("Ca SL va TP deu khong con mo")
            return 'both_closed'
            
        except Exception as e:
            logger.error(f"Loi kiem tra va huy lenh: {e}")
            import traceback
            traceback.print_exc()
            return None
