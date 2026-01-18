"""
Spot Trading Bot - Bot giao dich tu dong tren thi truong SPOT
Chien luoc: AR-GARCH Model (AutoRegressive - Generalized AutoRegressive Conditional Heteroskedasticity)
"""
import time
import logging
from datetime import datetime
import pandas as pd
import numpy as np
from binance_spot_client import BinanceSpotClient
import config
from arch import arch_model
from statsmodels.tsa.ar_model import AutoReg
from scipy import stats

# Cấu hình logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('spot_bot.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class SpotTradingBot:
    def __init__(self, symbol='BTCUSDT', interval='5m', trade_amount_usdt=100, ar_lags=5, garch_p=1, garch_q=1):
        """
        Khoi tao Spot Trading Bot voi AR-GARCH model
        
        Args:
            symbol: Cap giao dich (VD: BTCUSDT)
            interval: Khung thoi gian (1m, 5m, 15m, 1h, etc.)
            trade_amount_usdt: So tien USDT dung cho moi lenh
            ar_lags: So lag cho AR model (default: 5)
            garch_p: P parameter cho GARCH model (default: 1)
            garch_q: Q parameter cho GARCH model (default: 1)
        """
        self.symbol = symbol
        self.interval = interval
        self.trade_amount_usdt = trade_amount_usdt
        self.ar_lags = ar_lags
        self.garch_p = garch_p
        self.garch_q = garch_q
        self.client = BinanceSpotClient()
        self.position = None  # None, 'LONG'
        self.entry_price = 0
        self.is_running = False
        
        # AR-GARCH model parameters
        self.ar_model = None
        self.garch_model = None
        self.last_returns = []
        
        logger.info(f"Khoi tao Spot Trading Bot cho {symbol}")
        logger.info(f"Khung thoi gian: {interval}")
        logger.info(f"AR-GARCH Model: AR({ar_lags}) - GARCH({garch_p},{garch_q})")
        
    def calculate_returns(self, prices):
        """Tinh log returns"""
        prices = np.array(prices)
        returns = np.diff(np.log(prices))
        # Rescale to percentage and multiply by 100 for better GARCH convergence
        # GARCH works better when scale is between 1-1000
        return returns * 10000  # Scale up for optimizer convergence
    
    def fit_ar_model(self, returns):
        """Fit AR model cho returns"""
        try:
            # Remove NaN and infinite values
            returns_clean = returns[~np.isnan(returns) & ~np.isinf(returns)]
            
            if len(returns_clean) < self.ar_lags + 10:
                logger.warning(f"Khong du du lieu de fit AR model: {len(returns_clean)} samples")
                return None
            
            # Fit AutoRegressive model
            model = AutoReg(returns_clean, lags=self.ar_lags, trend='c')
            fitted_model = model.fit()
            
            logger.info(f"AR({self.ar_lags}) model fitted successfully")
            return fitted_model
            
        except Exception as e:
            logger.error(f"Loi fit AR model: {e}")
            return None
    
    def fit_garch_model(self, returns):
        """Fit GARCH model cho volatility"""
        try:
            # Remove NaN and infinite values
            returns_clean = returns[~np.isnan(returns) & ~np.isinf(returns)]
            
            if len(returns_clean) < 30:
                logger.warning(f"Khong du du lieu de fit GARCH model: {len(returns_clean)} samples")
                return None
            
            # Check and rescale if needed for optimizer convergence
            scale = np.std(returns_clean)
            if scale < 1 or scale > 1000:
                rescale_factor = 100 / scale if scale > 0 else 1
                returns_scaled = returns_clean * rescale_factor
                logger.info(f"Rescaling returns by {rescale_factor:.2f} for better convergence (scale: {scale:.4f})")
            else:
                returns_scaled = returns_clean
                rescale_factor = 1
            
            # Fit GARCH model with rescaled data
            model = arch_model(returns_scaled, vol='Garch', p=self.garch_p, q=self.garch_q, rescale=False)
            fitted_model = model.fit(disp='off', show_warning=False)
            
            # Store rescale factor for later use
            fitted_model.rescale_factor = rescale_factor
            
            logger.info(f"GARCH({self.garch_p},{self.garch_q}) model fitted successfully")
            return fitted_model
            
        except Exception as e:
            logger.error(f"Loi fit GARCH model: {e}")
            return None
    
    def predict_next_return(self, returns):
        """Du doan return tiep theo bang AR-GARCH"""
        try:
            # Fit AR model
            ar_model = self.fit_ar_model(returns)
            if ar_model is None:
                return None, None, None
            
            # Predict mean return
            forecast = ar_model.forecast(steps=1)
            predicted_return = forecast.iloc[0] if hasattr(forecast, 'iloc') else forecast[0]
            
            # Fit GARCH model for volatility
            garch_model = self.fit_garch_model(returns)
            if garch_model is None:
                predicted_volatility = np.std(returns[-20:])  # Fallback to simple std
                confidence = 0.5
            else:
                # Forecast volatility
                vol_forecast = garch_model.forecast(horizon=1)
                predicted_volatility = np.sqrt(vol_forecast.variance.values[-1, 0])
                
                # Scale back if we rescaled earlier
                if hasattr(garch_model, 'rescale_factor'):
                    predicted_volatility = predicted_volatility / garch_model.rescale_factor
                
                # Calculate confidence based on model fit
                confidence = min(0.95, max(0.5, 1 - (predicted_volatility / np.mean(np.abs(returns[-20:])))))
            
            return predicted_return, predicted_volatility, confidence
            
        except Exception as e:
            logger.error(f"Loi du doan return: {e}")
            return None, None, None
        
    def calculate_rsi(self, prices, period=14):
        """Tinh chi so RSI"""
        deltas = np.diff(prices)
        seed = deltas[:period+1]
        up = seed[seed >= 0].sum() / period
        down = -seed[seed < 0].sum() / period
        rs = up / down if down != 0 else 0
        rsi = np.zeros_like(prices)
        rsi[:period] = 100. - 100. / (1. + rs)

        for i in range(period, len(prices)):
            delta = deltas[i - 1]
            if delta > 0:
                upval = delta
                downval = 0.
            else:
                upval = 0.
                downval = -delta

            up = (up * (period - 1) + upval) / period
            down = (down * (period - 1) + downval) / period
            rs = up / down if down != 0 else 0
            rsi[i] = 100. - 100. / (1. + rs)

        return rsi
    
    def calculate_sma(self, prices, period):
        """Tinh Simple Moving Average (kept for reference)"""
        return pd.Series(prices).rolling(window=period).mean().values
        logger.info(f"AR-GARCH Model: AR({ar_lags}) - GARCH({garch_p},{garch_q})")
        
    def calculate_rsi(self, prices, period=14):
        """Tính chỉ số RSI"""
        deltas = np.diff(prices)
        seed = deltas[:period+1]
        up = seed[seed >= 0].sum() / period
        down = -seed[seed < 0].sum() / period
        rs = up / down if down != 0 else 0
        rsi = np.zeros_like(prices)
        rsi[:period] = 100. - 100. / (1. + rs)

        for i in range(period, len(prices)):
            delta = deltas[i - 1]
            if delta > 0:
                upval = delta
                downval = 0.
            else:
                upval = 0.
                downval = -delta

            up = (up * (period - 1) + upval) / period
            down = (down * (period - 1) + downval) / period
            rs = up / down if down != 0 else 0
            rsi[i] = 100. - 100. / (1. + rs)

        return rsi
    
    def calculate_sma(self, prices, period):
        """Tính Simple Moving Average"""
        return pd.Series(prices).rolling(window=period).mean().values
    
    def get_signals(self):
        """
        Phan tich thi truong va tao tin hieu giao dich voi AR-GARCH
        
        Returns:
            'BUY', 'SELL', hoac 'HOLD'
        """
        try:
            # Lay du lieu nen (can nhieu hon cho AR-GARCH)
            klines = self.client.get_klines(
                symbol=self.symbol,
                interval=self.interval,
                limit=1000  # Tang len de co du du lieu
            )
            
            if not klines:
                logger.error("Khong lay duoc du lieu klines")
                return 'HOLD'
            
            # Chuyen thanh DataFrame
            df = pd.DataFrame(klines)
            closes = df['close'].values
            
            # Tinh returns
            returns = self.calculate_returns(closes)
            
            # Du doan return va volatility
            predicted_return, predicted_volatility, confidence = self.predict_next_return(returns)
            
            if predicted_return is None:
                logger.warning("Khong du doan duoc, su dung RSI fallback")
                # Fallback to RSI
                rsi = self.calculate_rsi(closes, period=config.RSI_PERIOD)
                current_rsi = rsi[-1]
                
                if current_rsi < config.RSI_OVERSOLD:
                    return 'BUY'
                elif current_rsi > config.RSI_OVERBOUGHT:
                    return 'SELL'
                else:
                    return 'HOLD'
            
            current_price = closes[-1]
            
            # Tinh RSI de ket hop
            rsi = self.calculate_rsi(closes, period=config.RSI_PERIOD)
            current_rsi = rsi[-1]
            
            # Log thong tin
            logger.info(f"Gia: {current_price:.2f} | RSI: {current_rsi:.2f}")
            logger.info(f"AR-GARCH Forecast - Return: {predicted_return:.4f} | Volatility: {predicted_volatility:.4f} | Confidence: {confidence:.2f}")
            
            # Trading signals based on AR-GARCH + RSI
            # Normalize predicted return (since we scaled returns by 10000)
            normalized_return = predicted_return / 100  # Convert back to percentage scale
            
            # Tin hieu MUA: Du doan return duong, confidence cao, RSI thap
            if (normalized_return > 0.05 and  # Predicted positive return > 0.05%
                confidence > 0.6 and          # High confidence
                predicted_volatility < 500 and # Not too volatile (adjusted for scale)
                current_rsi < 65):            # RSI not overbought
                logger.info(f">>> TIN HIEU MUA: Predicted return {normalized_return:.4f}% with confidence {confidence:.2f}")
                return 'BUY'
            
            # Tin hieu BAN: Du doan return am, hoac RSI qua cao
            if (normalized_return < -0.05 or    # Predicted negative return
                current_rsi > config.RSI_OVERBOUGHT or  # RSI overbought
                (normalized_return < 0 and confidence > 0.6)):  # Negative with confidence
                logger.info(f">>> TIN HIEU BAN: Predicted return {normalized_return:.4f}% or overbought")
                return 'SELL'
            
            # Tin hieu BAN khan cap: Volatility tang dot ngot (risk management)
            if predicted_volatility > 800:  # Adjusted for scale
                logger.warning(f">>> CANH BAO: Volatility cao ({predicted_volatility:.2f}), can nhac ban")
                if self.position == 'LONG':
                    return 'SELL'
            
            return 'HOLD'
            
        except Exception as e:
            logger.error(f"Loi phan tich tin hieu: {e}")
            import traceback
            traceback.print_exc()
            return 'HOLD'
    
    def execute_buy(self):
        """Thực hiện lệnh mua"""
        try:
            # Lấy giá hiện tại
            current_price = self.client.get_current_price(self.symbol)
            if not current_price:
                logger.error("Khong lay duoc gia hien tai")
                return False
            
            # Tính số lượng coin cần mua
            quantity = self.trade_amount_usdt / current_price
            
            # Làm tròn số lượng (tùy theo symbol)
            # BTCUSDT thường yêu cầu 5-6 chữ số thập phân
            quantity = round(quantity, 5)
            
            logger.info(f"🛒 Đang mua {quantity} {self.symbol} @ {current_price:.2f} USDT")
            
            # Đặt lệnh mua market
            order = self.client.place_market_buy_order(
                symbol=self.symbol,
                quantity=quantity
            )
            
            if order:
                self.position = 'LONG'
                self.entry_price = current_price
                logger.info(f"Da MUA THANH CONG! Entry Price: {self.entry_price:.2f}")
                return True
            else:
                logger.error("Dat lenh mua that bai")
                return False
                
        except Exception as e:
            logger.error(f"Loi thuc hien lenh mua: {e}")
            return False
    
    def execute_sell(self):
        """Thực hiện lệnh bán"""
        try:
            # Lấy số dư coin hiện có
            # Lấy asset name từ symbol (VD: BTCUSDT -> BTC)
            base_asset = self.symbol.replace('USDT', '')
            
            balance = self.client.get_account_balance(asset=base_asset)
            if not balance or balance['free'] <= 0:
                logger.warning(f"Khong co {base_asset} de ban")
                return False
            
            quantity = balance['free']
            
            # Làm tròn
            quantity = round(quantity, 5)
            
            # Lấy giá hiện tại
            current_price = self.client.get_current_price(self.symbol)
            
            logger.info(f"Dang ban {quantity} {self.symbol} @ {current_price:.2f} USDT")
            
            # Tính lãi/lỗ
            if self.entry_price > 0:
                profit_pct = ((current_price - self.entry_price) / self.entry_price) * 100
                profit_usdt = (current_price - self.entry_price) * quantity
                logger.info(f"P&L: {profit_pct:.2f}% ({profit_usdt:.2f} USDT)")
            
            # Đặt lệnh bán market
            order = self.client.place_market_sell_order(
                symbol=self.symbol,
                quantity=quantity
            )
            
            if order:
                self.position = None
                self.entry_price = 0
                logger.info(f"Da BAN THANH CONG!")
                return True
            else:
                logger.error("Dat lenh ban that bai")
                return False
                
        except Exception as e:
            logger.error(f"Loi thuc hien lenh ban: {e}")
            return False
    
    def check_stop_loss_take_profit(self):
        """Kiểm tra stop loss và take profit"""
        if self.position != 'LONG' or self.entry_price == 0:
            return
        
        try:
            current_price = self.client.get_current_price(self.symbol)
            if not current_price:
                return
            
            profit_pct = ((current_price - self.entry_price) / self.entry_price) * 100
            
            # Stop Loss
            if profit_pct <= -config.STOP_LOSS_PERCENTAGE:
                logger.warning(f"STOP LOSS triggered! Loss: {profit_pct:.2f}%")
                self.execute_sell()
            
            # Take Profit
            elif profit_pct >= config.TAKE_PROFIT_PERCENTAGE:
                logger.info(f"TAKE PROFIT triggered! Profit: {profit_pct:.2f}%")
                self.execute_sell()
                
        except Exception as e:
            logger.error(f"Loi kiem tra SL/TP: {e}")
    
    def run(self, check_interval=60):
        """
        Chạy bot liên tục
        
        Args:
            check_interval: Thời gian chờ giữa các lần check (giây)
        """
        self.is_running = True
        logger.info("BOT SPOT DANG CHAY...")
        logger.info(f"Check interval: {check_interval} giay")
        logger.info("=" * 60)
        
        try:
            while self.is_running:
                try:
                    logger.info(f"\n{'=' * 60}")
                    logger.info(f"Kiem tra thi truong - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                    
                    # Kiểm tra số dư
                    balance = self.client.get_account_balance('USDT')
                    if balance:
                        logger.info(f"USDT Balance: {balance['free']:.2f}")
                    
                    # Kiểm tra SL/TP trước
                    self.check_stop_loss_take_profit()
                    
                    # Lấy tín hiệu
                    signal = self.get_signals()
                    logger.info(f"Tin hieu: {signal}")
                    
                    # Thực hiện giao dịch dựa trên tín hiệu
                    if signal == 'BUY' and self.position is None:
                        self.execute_buy()
                    elif signal == 'SELL' and self.position == 'LONG':
                        self.execute_sell()
                    elif signal == 'HOLD':
                        logger.info("Giu vi the hien tai")
                    
                    # Log vị thế hiện tại
                    if self.position:
                        current_price = self.client.get_current_price(self.symbol)
                        profit_pct = ((current_price - self.entry_price) / self.entry_price) * 100
                        logger.info(f"Position: {self.position} | Entry: {self.entry_price:.2f} | Current: {current_price:.2f} | P&L: {profit_pct:.2f}%")
                    else:
                        logger.info("Position: None")
                    
                    logger.info(f"Doi {check_interval} giay...")
                    time.sleep(check_interval)
                    
                except KeyboardInterrupt:
                    logger.info("\nNhan tin hieu dung tu nguoi dung")
                    break
                except Exception as e:
                    logger.error(f"Loi trong vong lap: {e}")
                    time.sleep(check_interval)
                    
        except KeyboardInterrupt:
            logger.info("\nDang dung bot...")
        finally:
            self.is_running = False
            logger.info("BOT DA DUNG")
    
    def stop(self):
        """Dừng bot"""
        self.is_running = False
        logger.info("Dang dung bot...")


if __name__ == "__main__":
    # Khoi tao bot voi AR-GARCH model
    bot = SpotTradingBot(
        symbol=config.SYMBOL,           # Cap giao dich
        interval='5m',                   # Khung thoi gian phan tich
        trade_amount_usdt=20,           # So tien USDT moi lenh
        ar_lags=5,                      # AR lags
        garch_p=1,                      # GARCH p parameter
        garch_q=1                       # GARCH q parameter
    )
    
    # Chay bot (kiem tra moi 60 giay)
    bot.run(check_interval=60)
