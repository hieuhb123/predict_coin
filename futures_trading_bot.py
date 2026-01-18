"""
Futures Trading Bot - Bot giao dich tu dong tren thi truong FUTURES
Chien luoc: Ensemble Model (LSTM + XGBoost + GARCH) for Real-time Prediction
"""
import time
import logging
import os
import pickle
from datetime import datetime
import pandas as pd
import numpy as np
from binance_futures_client import BinanceFuturesClient
import config
from tensorflow.keras.models import Sequential, load_model
from tensorflow.keras.layers import LSTM, Dense, Dropout, Input
from tensorflow.keras.optimizers import Adam
from sklearn.preprocessing import MinMaxScaler
import xgboost as xgb
from arch import arch_model

# Cấu hình logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('futures_bot.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class FuturesTradingBot:
    def __init__(self, symbol='BTCUSDT', interval='5m', trade_amount_usdt=100, leverage=5, use_ml=True):
        """
        Khoi tao Futures Trading Bot voi Ensemble ML Model
        
        Args:
            symbol: Cap giao dich (VD: BTCUSDT)
            interval: Khung thoi gian (1m, 5m, 15m, 1h, etc.)
            trade_amount_usdt: So tien USDT dung cho moi lenh
            leverage: Don bay (1-125x tuy symbol)
            use_ml: Su dung ML models (LSTM + XGBoost + GARCH)
        """
        self.symbol = symbol
        self.interval = interval
        self.trade_amount_usdt = trade_amount_usdt
        self.leverage = leverage
        self.use_ml = use_ml
        self.client = BinanceFuturesClient()
        self.position = None  # None, 'LONG', 'SHORT'
        self.entry_price = 0
        self.position_amount = 0
        self.is_running = False
        self.sl_tp_orders = None  # Lưu thông tin cặp SL/TP orders
        
        # ML Models
        self.lstm_model = None
        self.xgb_model = None
        self.scaler = MinMaxScaler()
        self.lstm_sequence_length = 50  # Tăng từ 20 để học pattern tốt hơn
        self.model_trained = False
        
        # Model file paths
        self.model_dir = 'models'
        self.lstm_model_path = f'{self.model_dir}/lstm_model_{symbol}.keras'
        self.xgb_model_path = f'{self.model_dir}/xgb_model_{symbol}.pkl'
        self.scaler_path = f'{self.model_dir}/scaler_{symbol}.pkl'
        
        # Create models directory if not exists
        if not os.path.exists(self.model_dir):
            os.makedirs(self.model_dir)
            logger.info(f"Created models directory: {self.model_dir}")
        
        # Load existing models if available
        self.load_models()
        
        # Historical data cache
        self.price_history = []
        self.feature_history = []
        self.klines_cache = None  # Cache 1000 nến để tối ưu
        self.last_update_time = 0  # Timestamp cập nhật cache
        
        # Cau hinh leverage va margin type
        self.setup_trading_config()
        
        logger.info(f"Khoi tao Futures Trading Bot cho {symbol}")
        logger.info(f"Khung thoi gian: {interval}")
        logger.info(f"So tien giao dich: {trade_amount_usdt} USDT")
        logger.info(f"Leverage: {leverage}x")
        logger.info(f"ML Model: {'ENABLED (LSTM + XGBoost + GARCH)' if self.use_ml else 'DISABLED (RSI fallback)'}")
        
    def setup_trading_config(self):
        """Cấu hình leverage và margin type"""
        try:
            # Đặt leverage
            self.client.set_leverage(self.symbol, self.leverage)
            logger.info(f"Da dat leverage {self.leverage}x")
            
            # Đặt margin type (CROSSED)
            try:
                self.client.set_margin_type(self.symbol, 'CROSSED')
                logger.info("Da dat margin type: CROSSED")
            except Exception as e:
                # Nếu đã set margin type rồi thì sẽ bị lỗi, có thể bỏ qua
                logger.info(f"Margin type: {e}")
                
        except Exception as e:
            logger.error(f"Loi cau hinh trading: {e}")
    
    def save_models(self):
        """Luu cac models da train"""
        try:
            if self.lstm_model is not None:
                self.lstm_model.save(self.lstm_model_path)
                logger.info(f"Da luu LSTM model: {self.lstm_model_path}")
            
            if self.xgb_model is not None:
                with open(self.xgb_model_path, 'wb') as f:
                    pickle.dump(self.xgb_model, f)
                logger.info(f"Da luu XGBoost model: {self.xgb_model_path}")
            
            # Save scaler
            with open(self.scaler_path, 'wb') as f:
                pickle.dump(self.scaler, f)
            logger.info(f"Da luu Scaler: {self.scaler_path}")
            
        except Exception as e:
            logger.error(f"Loi luu models: {e}")
    
    def load_models(self):
        """Load cac models da train truoc do"""
        try:
            # Load LSTM model
            if os.path.exists(self.lstm_model_path):
                self.lstm_model = load_model(self.lstm_model_path)
                logger.info(f"Da load LSTM model: {self.lstm_model_path}")
                self.model_trained = True
            
            # Load XGBoost model
            if os.path.exists(self.xgb_model_path):
                with open(self.xgb_model_path, 'rb') as f:
                    self.xgb_model = pickle.load(f)
                logger.info(f"Da load XGBoost model: {self.xgb_model_path}")
            
            # Load scaler
            if os.path.exists(self.scaler_path):
                with open(self.scaler_path, 'rb') as f:
                    self.scaler = pickle.load(f)
                logger.info(f"Da load Scaler: {self.scaler_path}")
            
            if self.model_trained:
                logger.info("==> Models da duoc load, KHONG CAN train lai!")
            else:
                logger.info("==> Chua co models, se train lan dau tien")
                
        except Exception as e:
            logger.error(f"Loi load models: {e}")
            self.model_trained = False
    
    def create_features(self, df):
        """Tao features cho ML models"""
        try:
            closes = df['close'].values
            highs = df['high'].values
            lows = df['low'].values
            volumes = df['volume'].values
            
            features = {}
            
            # Price-based features
            features['returns'] = pd.Series(closes).pct_change().fillna(0).values * 100
            features['log_returns'] = np.diff(np.log(closes), prepend=0)
            
            # Technical indicators
            features['rsi'] = self.calculate_rsi(closes)
            features['sma_10'] = pd.Series(closes).rolling(10).mean().bfill().values
            features['sma_20'] = pd.Series(closes).rolling(20).mean().bfill().values
            features['ema_10'] = pd.Series(closes).ewm(span=10).mean().values
            
            # Volatility
            features['volatility'] = pd.Series(closes).rolling(20).std().bfill().values
            
            # Price position
            features['high_low_ratio'] = (highs - lows) / closes
            features['close_open_ratio'] = (closes - df['open'].values) / df['open'].values
            
            # Volume
            features['volume_sma'] = pd.Series(volumes).rolling(10).mean().bfill().values
            features['volume_ratio'] = volumes / features['volume_sma']
            
            # Momentum
            features['momentum_5'] = (closes - pd.Series(closes).shift(5).bfill().values) / closes
            features['momentum_10'] = (closes - pd.Series(closes).shift(10).bfill().values) / closes
            
            return pd.DataFrame(features)
        except Exception as e:
            logger.error(f"Loi tao features: {e}")
            return None
    
    def build_lstm_model(self, input_shape):
        """Xay dung LSTM model"""
        model = Sequential([
            Input(shape=input_shape),
            LSTM(128, return_sequences=True),  # Tăng units
            Dropout(0.3),
            LSTM(64, return_sequences=True),  # Thêm layer
            Dropout(0.3),
            LSTM(32, return_sequences=False),
            Dropout(0.2),
            Dense(32, activation='relu'),  # Tăng units
            Dense(16, activation='relu'),
            Dense(1)  # Linear output (không dùng tanh)
        ])
        model.compile(optimizer=Adam(learning_rate=0.0005), loss='mse', metrics=['mae'])  # Giảm learning rate
        return model
    
    def prepare_lstm_data(self, features, sequence_length=20, is_training=False):
        """Chuan bi du lieu cho LSTM
        
        Args:
            features: DataFrame chứa features
            sequence_length: Độ dài chuỗi cho LSTM
            is_training: True nếu đang train (fit_transform), False nếu predict (transform only)
        """
        try:
            if len(features) < sequence_length + 10:
                return None, None
            
            # Scale features
            if is_training:
                # TRAINING: Fit scaler với dữ liệu mới
                scaled_features = self.scaler.fit_transform(features)
            else:
                # PREDICTION: Chỉ transform, KHÔNG fit lại
                scaled_features = self.scaler.transform(features)
            
            X, y = [], []
            for i in range(sequence_length, len(scaled_features)):
                X.append(scaled_features[i-sequence_length:i])
                # Target: next return (% change)
                # Không dùng tanh nữa, clip vào [-10, 10] để giữ nguyên độ lớn
                next_return = features.iloc[i]['returns'] if i < len(features) else 0
                y.append(np.clip(next_return / 10.0, -1, 1))  # Scale to [-1, 1] for training
            
            return np.array(X), np.array(y)
        except Exception as e:
            logger.error(f"Loi chuan bi LSTM data: {e}")
            return None, None
    
    def train_models(self, df):
        """Train ensemble models (LSTM + XGBoost)"""
        try:
            logger.info("=" * 60)
            logger.info("BAT DAU TRAIN MODELS...")
            logger.info("=" * 60)
            
            if len(df) < 100:
                logger.warning("Khong du du lieu de train models")
                return False
            
            # Create features
            features = self.create_features(df)
            if features is None:
                return False
            
            # Train LSTM
            logger.info("Training LSTM model...")
            X_lstm, y_lstm = self.prepare_lstm_data(features, self.lstm_sequence_length, is_training=True)
            if X_lstm is not None and len(X_lstm) > 0:
                if self.lstm_model is None:
                    self.lstm_model = self.build_lstm_model((self.lstm_sequence_length, X_lstm.shape[2]))
                
                self.lstm_model.fit(X_lstm, y_lstm, epochs=20, batch_size=32, verbose=0, validation_split=0.2)
                logger.info("✓ LSTM model trained successfully")
            
            # Train XGBoost
            logger.info("Training XGBoost model...")
            X_xgb = features.iloc[self.lstm_sequence_length:].values
            y_xgb = features.iloc[self.lstm_sequence_length:]['returns'].values
            
            self.xgb_model = xgb.XGBRegressor(
                n_estimators=100,
                learning_rate=0.1,
                max_depth=5,
                random_state=42
            )
            self.xgb_model.fit(X_xgb, y_xgb, verbose=False)
            logger.info("✓ XGBoost model trained successfully")
            
            self.model_trained = True
            
            # SAVE MODELS sau khi train
            self.save_models()
            
            logger.info("=" * 60)
            logger.info("TRAIN MODELS HOAN TAT VA DA LUU!")
            logger.info("=" * 60)
            
            return True
            
        except Exception as e:
            logger.error(f"Loi train models: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def should_retrain(self, hours=24):
        """
        Kiem tra xem co nen retrain models khong
        (Dua tren thoi gian file model duoc tao)
        """
        try:
            if not os.path.exists(self.lstm_model_path):
                return True
            
            # Kiem tra thoi gian file duoc tao
            file_time = os.path.getmtime(self.lstm_model_path)
            current_time = datetime.now().timestamp()
            hours_passed = (current_time - file_time) / 3600
            
            if hours_passed > hours:
                logger.info(f"Model da cu hon {hours} gio, nen retrain")
                return True
            else:
                logger.info(f"Model van con moi ({hours_passed:.1f} gio), khong can retrain")
                return False
                
        except Exception as e:
            logger.error(f"Loi kiem tra retrain: {e}")
            return False
    
    def force_retrain(self):
        """Force retrain models voi du lieu moi"""
        try:
            logger.info("FORCE RETRAIN MODELS...")
            
            # Lay du lieu moi
            klines = self.client.get_klines(
                symbol=self.symbol,
                interval=self.interval,
                limit=1000
            )
            
            if not klines:
                logger.error("Khong lay duoc du lieu de retrain")
                return False
            
            df = pd.DataFrame(klines)
            return self.train_models(df)
            
        except Exception as e:
            logger.error(f"Loi force retrain: {e}")
            return False
    
    def delete_models(self):
        """Xoa tat ca models da luu"""
        try:
            if os.path.exists(self.lstm_model_path):
                os.remove(self.lstm_model_path)
                logger.info(f"Da xoa LSTM model")
            
            if os.path.exists(self.xgb_model_path):
                os.remove(self.xgb_model_path)
                logger.info(f"Da xoa XGBoost model")
            
            if os.path.exists(self.scaler_path):
                os.remove(self.scaler_path)
                logger.info(f"Da xoa Scaler")
            
            self.lstm_model = None
            self.xgb_model = None
            self.scaler = MinMaxScaler()
            self.model_trained = False
            
            logger.info("Da xoa tat ca models")
            
        except Exception as e:
            logger.error(f"Loi xoa models: {e}")
    
    def predict_with_ensemble(self, df):
        """Du doan voi ensemble models"""
        try:
            # Create features
            features = self.create_features(df)
            if features is None:
                return None, None, 0.5
            
            predictions = []
            confidences = []
            
            # LSTM prediction
            if self.lstm_model is not None:
                X_lstm, _ = self.prepare_lstm_data(features, self.lstm_sequence_length, is_training=False)
                if X_lstm is not None and len(X_lstm) > 0:
                    lstm_pred = self.lstm_model.predict(X_lstm[-1:], verbose=0)[0][0]
                    # Scale back: lstm_pred đã được clip vào [-1, 1], nhân 10 để về % returns
                    predictions.append(lstm_pred * 10.0)  # Scale back to returns range
                    confidences.append(0.5)  # Tăng weight cho LSTM
            
            # XGBoost prediction
            if self.xgb_model is not None:
                X_xgb = features.iloc[-1:].values
                xgb_pred = self.xgb_model.predict(X_xgb)[0]
                predictions.append(xgb_pred)
                confidences.append(0.3)  # Weight for XGBoost
            
            # GARCH for volatility
            try:
                returns = features['returns'].values
                returns_clean = returns[~np.isnan(returns) & ~np.isinf(returns)]
                
                if len(returns_clean) > 30:
                    # Rescale for GARCH convergence
                    scale = np.std(returns_clean)
                    rescale_factor = 100 / scale if scale > 0 else 1
                    returns_scaled = returns_clean * rescale_factor
                    
                    garch = arch_model(returns_scaled[-100:], vol='Garch', p=1, q=1, rescale=False)
                    garch_fitted = garch.fit(disp='off', show_warning=False)
                    vol_forecast = garch_fitted.forecast(horizon=1)
                    predicted_vol = np.sqrt(vol_forecast.variance.values[-1, 0]) / rescale_factor
                else:
                    predicted_vol = np.std(returns_clean[-20:])
            except:
                predicted_vol = np.std(features['returns'].values[-20:])
            
            # RSI as additional signal
            rsi = features['rsi'].values[-1]
            rsi_signal = (50 - rsi) / 50  # Normalize RSI to signal
            predictions.append(rsi_signal)
            confidences.append(0.3)  # Weight for RSI
            
            print(predictions)
            # Ensemble prediction (weighted average)
            if len(predictions) > 0:
                weights = np.array(confidences[:len(predictions)])
                weights = weights / weights.sum()
                ensemble_pred = np.average(predictions, weights=weights)
                
                # Calculate REAL confidence based on:
                # 1. Consensus between models (low std = high confidence)
                # 2. Signal strength (high |prediction| = high confidence)
                # 3. Low volatility = high confidence
                
                # Consensus: standard deviation of predictions (0-1 scale)
                pred_std = np.std(predictions) if len(predictions) > 1 else 0
                consensus_score = np.exp(-pred_std * 2)  # 0-1, higher = better consensus
                
                # Signal strength: how far from neutral (0)
                signal_strength = min(abs(ensemble_pred) * 2, 1.0)  # 0-1
                
                # Volatility score: lower volatility = higher confidence
                vol_score = 1.0 / (1.0 + predicted_vol / 2.0)  # 0-1
                
                # Combined confidence (weighted average)
                confidence = (consensus_score * 0.4 + 
                             signal_strength * 0.4 + 
                             vol_score * 0.2)
            else:
                ensemble_pred = 0
                confidence = 0.5
            
            return ensemble_pred, predicted_vol, confidence
            # print(predictions)
            # return predictions[0], predicted_vol, confidences[0]
        except Exception as e:
            logger.error(f"Loi du doan ensemble: {e}")
            return None, None, 0.5
    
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
        """Tính Simple Moving Average"""
        return pd.Series(prices).rolling(window=period).mean().values
    
    def get_signals(self):
        """
        Phan tich thi truong va tao tin hieu giao dich voi Ensemble ML
        
        Returns:
            'BUY' (Long), 'SELL' (Short), hoac 'HOLD'
        """
        try:
            # Tối ưu: Chỉ lấy 1000 nến 1 lần, sau đó append nến mới
            current_time = time.time()
            
            # Lần đầu hoặc cache quá cũ (>5 phút) → Lấy lại 1000 nến
            if self.klines_cache is None or (current_time - self.last_update_time) > 300:
                logger.info("Cache trong hoac cu, lay 1000 nen moi...")
                klines = self.client.get_klines(
                    symbol=self.symbol,
                    interval=self.interval,
                    limit=1000
                )
                if not klines:
                    logger.error("Khong lay duoc du lieu klines")
                    return 'HOLD'
                
                self.klines_cache = pd.DataFrame(klines)
                self.last_update_time = current_time
                logger.info(f"Da cache {len(self.klines_cache)} nen")
            
            else:
                # Chỉ lấy nến mới nhất và append vào cache
                new_klines = self.client.get_klines(
                    symbol=self.symbol,
                    interval=self.interval,
                    limit=2  # Chỉ lấy 2 nến mới nhất
                )
                
                if new_klines:
                    # Append nến mới vào cache
                    new_df = pd.DataFrame(new_klines)
                    self.klines_cache = pd.concat([self.klines_cache, new_df]).drop_duplicates(subset=['timestamp']).tail(1000)
                    self.last_update_time = current_time
                    logger.info("Da cap nhat nen moi vao cache")
            
            df = self.klines_cache
            closes = df['close'].values
            current_price = closes[-1]
            
            # Train models neu chua train LAN DAU
            if self.use_ml and not self.model_trained and len(df) >= 100:
                logger.info("Chua co models, training ML models LAN DAU...")
                self.train_models(df)
            
            # Kiem tra nen retrain dinh ky (24 gio)
            elif self.use_ml and self.model_trained and self.should_retrain(hours=24):
                logger.info("Models da cu, retraining voi du lieu moi...")
                self.train_models(df)
            
            # Use ML prediction if available
            if self.use_ml and self.model_trained:
                # Get ensemble prediction
                prediction, volatility, confidence = self.predict_with_ensemble(df)
                
                if prediction is not None:
                    logger.info(f"ML Ensemble - Signal: {prediction:.4f} | Volatility: {volatility:.4f} | Confidence: {confidence:.2f}")
                    
                    # Lưu prediction và confidence cho UI
                    self.last_confidence = confidence
                    
                    # Trading signals based on ensemble (AGGRESSIVE MODE - Tang tan suat giao dich)
                    # Signal > 0.15: LONG (giam tu 0.3 -> 0.15)
                    if prediction > 0.13 and confidence > 0.4 and volatility < 7.0:
                        logger.info(f">>> ML TIN HIEU LONG: Signal {prediction:.4f} with confidence {confidence:.2f}")
                        self.last_signal = 'BUY'
                        return 'BUY'
                    
                    # Signal < -0.15: SHORT (giam tu -0.3 -> -0.15)
                    elif prediction < -0.13 and confidence > 0.4 and volatility < 7.0:
                        logger.info(f">>> ML TIN HIEU SHORT: Signal {prediction:.4f} with confidence {confidence:.2f}")
                        self.last_signal = 'SELL'
                        return 'SELL'
                    
                    # High volatility: Risk management
                    elif volatility > 10.0:
                        logger.warning(f">>> CANH BAO: Volatility cao ({volatility:.2f})")
                        if self.position is not None:
                            signal = 'SELL' if self.position == 'LONG' else 'BUY'
                            self.last_signal = signal
                            return signal
                    
                    # Weak signals: HOLD
                    else:
                        logger.info(f"Signal yeu ({prediction:.4f}), giu vi the")
                        self.last_signal = 'HOLD'
                        return 'HOLD'
            
            # Fallback to RSI strategy (CHI DUNG KHI ML CHUA TRAIN)
            logger.info("CANH BAO: ML models chua train, dang su dung RSI fallback")
            rsi = self.calculate_rsi(closes, period=config.RSI_PERIOD)
            sma_short = self.calculate_sma(closes, period=config.MA_SHORT_PERIOD)
            sma_long = self.calculate_sma(closes, period=config.MA_LONG_PERIOD)
            
            current_rsi = rsi[-1]
            current_sma_short = sma_short[-1]
            current_sma_long = sma_long[-1]
            
            # Set default confidence for RSI fallback
            self.last_confidence = 0.5
            
            logger.info(f"Gia: {current_price:.2f} | RSI: {current_rsi:.2f} | SMA{config.MA_SHORT_PERIOD}: {current_sma_short:.2f} | SMA{config.MA_LONG_PERIOD}: {current_sma_long:.2f}")
            
            # Tin hieu MUA LONG: RSI < 40 (tang tu 30) HOAC SMA ngan cat len SMA dai
            if (current_rsi < 40 and current_sma_short > current_sma_long) or \
               (current_sma_short > current_sma_long and sma_short[-2] <= sma_long[-2]):
                self.last_signal = 'BUY'
                return 'BUY'
            
            # Tin hieu BAN SHORT: RSI > 60 (giam tu 70) HOAC SMA ngan cat xuong SMA dai
            if (current_rsi > 60 and current_sma_short < current_sma_long) or \
               (current_sma_short < current_sma_long and sma_short[-2] >= sma_long[-2]):
                self.last_signal = 'SELL'
                return 'SELL'
            
            self.last_signal = 'HOLD'
            return 'HOLD'
            
        except Exception as e:
            logger.error(f"Loi phan tich tin hieu: {e}")
            import traceback
            traceback.print_exc()
            return 'HOLD'
    
    def get_current_position(self):
        """Lấy vị thế hiện tại từ API"""
        try:
            positions = self.client.get_futures_position(self.symbol)
            if positions:
                for pos in positions:
                    amt = float(pos.get('positionAmt', 0))
                    if amt != 0:
                        self.position_amount = amt
                        self.entry_price = float(pos.get('entryPrice', 0))
                        
                        if amt > 0:
                            self.position = 'LONG'
                        else:
                            self.position = 'SHORT'
                        
                        logger.info(f"Vi the hien tai: {self.position} | Amount: {amt} | Entry: {self.entry_price:.2f}")
                        return
            
            self.position = None
            self.position_amount = 0
            self.entry_price = 0
            
        except Exception as e:
            logger.error(f"Loi lay vi the: {e}")
    
    def execute_long(self):
        """Thực hiện lệnh mở Long"""
        try:
            # Lấy giá hiện tại
            current_price = self.client.get_current_price(self.symbol)
            if not current_price:
                logger.error("Khong lay duoc gia hien tai")
                return False
            
            # Tính số lượng (có leverage)
            quantity = (self.trade_amount_usdt * self.leverage) / current_price
            quantity = round(quantity, 3)
            
            logger.info(f"Dang MO LONG {quantity} {self.symbol} @ {current_price:.2f} USDT")
            
            # Đặt lệnh BUY (mở Long)
            order = self.client.place_market_order(
                symbol=self.symbol,
                side='BUY',
                quantity=quantity
            )
            
            if order:
                self.position = 'LONG'
                self.entry_price = current_price
                self.position_amount = quantity
                
                # Đặt Stop Loss và Take Profit
                self.set_sl_tp('LONG', quantity, current_price)
                
                logger.info(f"Da MO LONG THANH CONG! Entry: {self.entry_price:.2f}")
                return True
            else:
                logger.error("Dat lenh Long that bai")
                return False
                
        except Exception as e:
            logger.error(f"Loi mo Long: {e}")
            return False
    
    def execute_short(self):
        """Thực hiện lệnh mở Short"""
        try:
            # Lấy giá hiện tại
            current_price = self.client.get_current_price(self.symbol)
            if not current_price:
                logger.error("Khong lay duoc gia hien tai")
                return False
            
            # Tính số lượng (có leverage)
            quantity = (self.trade_amount_usdt * self.leverage) / current_price
            quantity = round(quantity, 3)
            
            logger.info(f"Dang MO SHORT {quantity} {self.symbol} @ {current_price:.2f} USDT")
            
            # Đặt lệnh SELL (mở Short)
            order = self.client.place_market_order(
                symbol=self.symbol,
                side='SELL',
                quantity=quantity
            )
            
            if order:
                self.position = 'SHORT'
                self.entry_price = current_price
                self.position_amount = -quantity
                
                # Đặt Stop Loss và Take Profit
                self.set_sl_tp('SHORT', quantity, current_price)
                
                logger.info(f"Da MO SHORT THANH CONG! Entry: {self.entry_price:.2f}")
                return True
            else:
                logger.error("Dat lenh Short that bai")
                return False
                
        except Exception as e:
            logger.error(f"Loi mo Short: {e}")
            return False
    
    def set_sl_tp(self, position_type, quantity, entry_price):
        """Đặt Stop Loss và Take Profit - Tự động hủy lệnh còn lại khi một lệnh thực thi"""
        try:
            if position_type == 'LONG':
                # Long: SL thấp hơn entry, TP cao hơn entry
                sl_price = entry_price*(1 - config.STOP_LOSS_PERCENTAGE / (100*self.leverage))
                tp_price = entry_price*(1 + config.TAKE_PROFIT_PERCENTAGE / (100*self.leverage))
                side = 'SELL'  # Đóng LONG bằng SELL
                
            else:  # SHORT
                # Short: SL cao hơn entry, TP thấp hơn entry
                sl_price = entry_price*(1 + config.STOP_LOSS_PERCENTAGE / (100*self.leverage))
                tp_price = entry_price*(1 - config.TAKE_PROFIT_PERCENTAGE / (100*self.leverage))
                side = 'BUY'  # Đóng SHORT bằng BUY
            
            # Đặt cả SL và TP cùng lúc, lưu order IDs
            self.sl_tp_orders = self.client.place_sl_tp_orders(
                symbol=self.symbol,
                side=side,
                quantity=quantity,
                stop_loss_price=round(sl_price, 2),
                take_profit_price=round(tp_price, 2)
            )
            
            if self.sl_tp_orders:
                print(entry_price , sl_price, tp_price)
                logger.info(f"Da dat SL: {sl_price:.2f} | TP: {tp_price:.2f}")
                logger.info(f"SL Order ID: {self.sl_tp_orders['stop_loss_order_id']}")
                logger.info(f"TP Order ID: {self.sl_tp_orders['take_profit_order_id']}")
            else:
                logger.error("Khong dat duoc SL/TP orders")
            
        except Exception as e:
            logger.error(f"Loi dat SL/TP: {e}")
    
    def close_position(self):
        """Đóng vị thế hiện tại"""
        try:
            if self.position is None:
                logger.info("Khong co vi the de dong")
                return False
            
            logger.info(f"Dang dong vi the {self.position}...")
            self.client.cancel_all_orders(self.symbol) 
            # Đóng vị thế
            result = self.client.close_position(self.symbol)
            
            if result:
                # Tính lãi/lỗ
                current_price = self.client.get_current_price(self.symbol)
                if self.position == 'LONG':
                    profit_pct = ((current_price - self.entry_price) / self.entry_price) * 100
                else:  # SHORT
                    profit_pct = ((self.entry_price - current_price) / self.entry_price) * 100
                
                profit_usdt = (self.trade_amount_usdt * self.leverage) * (profit_pct / 100)
                
                logger.info(f"Da dong vi the! P&L: {profit_pct:.2f}% ({profit_usdt:.2f} USDT)")
                
                self.position = None
                self.entry_price = 0
                self.position_amount = 0
                self.sl_tp_orders = None  # Reset SL/TP orders
                
                # Hủy tất cả lệnh đang chờ
                self.cancel_all_orders()
                return True
            else:
                logger.error("Dong vi the that bai")
                return False
                
        except Exception as e:
            logger.error(f"Loi dong vi the: {e}")
            return False
    
    def cancel_all_orders(self):
        """Hủy tất cả lệnh đang chờ"""
        try:
            open_orders = self.client.get_open_orders(self.symbol)
            if open_orders:
                for order in open_orders:
                    self.client.cancel_order(self.symbol, order['orderId'])
                logger.info(f"Da huy {len(open_orders)} lenh")
        except Exception as e:
            logger.error(f"Loi huy lenh: {e}")
    
    def calculate_pnl(self):
        """Tính lãi/lỗ chưa thực hiện (unrealized PnL)"""
        if self.position is None or self.entry_price == 0:
            return 0, 0
        
        try:
            current_price = self.client.get_current_price(self.symbol)
            if not current_price:
                return 0, 0
            
            if self.position == 'LONG':
                profit_pct = ((current_price - self.entry_price) / self.entry_price) * 100
            else:  # SHORT
                profit_pct = ((self.entry_price - current_price) / self.entry_price) * 100
            
            profit_usdt = (self.trade_amount_usdt * self.leverage) * (profit_pct / 100)
            
            return profit_pct, profit_usdt
            
        except Exception as e:
            logger.error(f"Loi tinh PnL: {e}")
            return 0, 0
    
    def run(self, check_interval=60):
        """
        Chạy bot liên tục
        
        Args:
            check_interval: Thời gian chờ giữa các lần check (giây)
        """
        self.is_running = True
        logger.info("BOT FUTURES DANG CHAY...")
        logger.info(f"Check interval: {check_interval} giay")
        logger.info("=" * 60)
        
        try:
            while self.is_running:
                try:
                    logger.info(f"\n{'=' * 60}")
                    logger.info(f"Kiem tra thi truong - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                    
                    # Kiểm tra số dư
                    balance = self.client.get_futures_balance('USDT')
                    if balance:
                        logger.info(f"USDT Balance: {balance['available']:.2f}")
                    
                    # Cập nhật vị thế hiện tại từ API
                    self.get_current_position()
                    
                    # Lấy tín hiệu
                    signal = self.get_signals()
                    logger.info(f"Tin hieu: {signal}")
                    
                    # Kiểm tra và hủy lệnh SL/TP còn lại nếu một lệnh đã fill
                    if self.position and self.sl_tp_orders:
                        logger.info("=== KIEM TRA SL/TP ORDERS ===")
                        logger.info(f"Vi the hien tai: {self.position}")
                        logger.info(f"SL/TP Orders: {self.sl_tp_orders}")
                        
                        status = self.client.check_and_cancel_opposite_orders(self.symbol, self.sl_tp_orders)
                        logger.info(f"Ket qua kiem tra: {status}")
                        
                        if status in ['sl_filled', 'tp_filled', 'both_closed']:
                            logger.warning(f"!!! SL/TP status: {status}, RESET VI THE !!!")
                            self.position = None
                            self.entry_price = 0
                            self.position_amount = 0
                            self.sl_tp_orders = None
                            logger.info("Da reset vi the va SL/TP orders")
                    elif self.position and not self.sl_tp_orders:
                        logger.warning("Co vi the nhung khong co SL/TP orders!")
                    
                    # Thực hiện giao dịch dựa trên tín hiệu
                    if signal == 'BUY':
                        if self.position is None:
                            # Không có vị thế → Mở LONG
                            self.execute_long()
                        elif self.position == 'SHORT':
                            # Đang SHORT mà signal BUY → Đóng SHORT và mở LONG
                            logger.info("Signal BUY, dong SHORT va mo LONG")
                            self.close_position()
                            time.sleep(2)  # Chờ đóng lệnh xong
                            self.execute_long()
                        else:
                            # Đang LONG → Giữ vị thế
                            logger.info("Dang LONG, giu vi the")
                    
                    elif signal == 'SELL':
                        if self.position is None:
                            # Không có vị thế → Mở SHORT
                            self.execute_short()
                        elif self.position == 'LONG':
                            # Đang LONG mà signal SELL → Đóng LONG và mở SHORT
                            logger.info("Signal SELL, dong LONG va mo SHORT")
                            self.close_position()
                            time.sleep(2)  # Chờ đóng lệnh xong
                            self.execute_short()
                        else:
                            # Đang SHORT → Giữ vị thế
                            logger.info("Dang SHORT, giu vi the")
                    
                    else:  # signal == 'HOLD'
                        logger.info("Signal HOLD, giu vi the hien tai")
                    
                    # Log vị thế hiện tại và PnL
                    if self.position:
                        profit_pct, profit_usdt = self.calculate_pnl()
                        current_price = self.client.get_current_price(self.symbol)
                        logger.info(f"Position: {self.position} | Entry: {self.entry_price:.2f} | Current: {current_price:.2f} | P&L: {profit_pct:.2f}% ({profit_usdt:.2f} USDT)")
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
    # Khởi tạo bot với các tham số mong muốn
    bot = FuturesTradingBot(
        symbol=config.SYMBOL,           # Cặp giao dịch
        interval='5m',                   # Khung thời gian phân tích
        trade_amount_usdt=20,           # Số tiền USDT mỗi lệnh
        leverage=5                       # Đòn bẩy 5x
    )
    
    # Chạy bot (kiểm tra mỗi 60 giây)
    bot.run(check_interval=60)
