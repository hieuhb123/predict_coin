# 🤖 Binance Trading Bot

Bot giao dịch tự động cho sàn Binance hỗ trợ cả **SPOT** và **FUTURES** với các chiến lược kỹ thuật phổ biến.

## ✨ Tính năng

- 🔌 **Kết nối Binance API** (Testnet & Mainnet)
- 🟢 **Spot Trading Bot** - Giao dịch thị trường spot
- 🔵 **Futures Trading Bot** - Giao dịch futures với leverage
- 📊 **Các chiến lược giao dịch:**
  - RSI (Relative Strength Index)
  - Moving Average Crossover (SMA)
  - Chiến lược kết hợp tự động
- 💰 **Quản lý rủi ro:**
  - Stop Loss tự động
  - Take Profit tự động
  - Position sizing thông minh
- ⚡ **Futures Features:**
  - Đòn bẩy (Leverage) linh hoạt (1-125x)
  - Hỗ trợ Long & Short
  - Margin type: CROSSED/ISOLATED
  - Auto SL/TP cho từng vị thế
- 🎯 **Auto Trading Mode** - Giao dịch tự động 24/7
- 📝 **Logging chi tiết** - Theo dõi mọi giao dịch

## 🚀 Cài đặt

### 1. Clone hoặc tải project

```bash
cd d:\code\predict_coin
```

### 2. Cài đặt các thư viện

```bash
pip install -r requirements.txt
```

### 3. Cấu hình API Keys

1. Tạo tài khoản Binance: https://www.binance.com
2. Lấy API Keys: https://www.binance.com/en/my/settings/api-management
3. Copy file `.env.example` thành `.env`:
   ```bash
   copy .env.example .env
   ```
4. Điền API keys vào file `.env`:
   ```
   BINANCE_API_KEY=your_api_key_here
   BINANCE_API_SECRET=your_api_secret_here
   ```

### 4. Cấu hình bot

Chỉnh sửa file `.env` để cấu hình bot:

```env
# API Keys
BINANCE_API_KEY=your_api_key_here
BINANCE_API_SECRET=your_api_secret_here

# Môi trường (True = Testnet, False = Mainnet)
TESTNET=True

# Cấu hình giao dịch
SYMBOL=BTCUSDT
TRADE_QUANTITY=0.001
STOP_LOSS_PERCENTAGE=2.0
TAKE_PROFIT_PERCENTAGE=3.0
```

## 📖 Sử dụng

### Chạy Bot Spot

Chạy bot giao dịch spot với các tham số mặc định:

```bash
python main.py --mode spot
```

Hoặc tùy chỉnh:

```bash
python main.py --mode spot --symbol ETHUSDT --amount 50 --interval 15m
```

### Chạy Bot Futures

Chạy bot giao dịch futures:

```bash
python main.py --mode futures
```

Hoặc tùy chỉnh với leverage:

```bash
python main.py --mode futures --symbol BTCUSDT --amount 30 --leverage 10 --interval 5m
```

### Chạy trực tiếp từ file bot

**Spot Bot:**
```bash
python spot_trading_bot.py
```

**Futures Bot:**
```bash
python futures_trading_bot.py
```

### Tham số dòng lệnh

```
--mode          : spot, futures (bắt buộc)
--symbol        : Cặp giao dịch (mặc định: BTCUSDT)
--interval      : Khung thời gian (1m, 5m, 15m, 1h, etc.) (mặc định: 5m)
--amount        : Số tiền USDT mỗi lệnh (mặc định: 20)
--leverage      : Đòn bẩy futures (mặc định: 5)
--check-interval: Thời gian giữa các lần kiểm tra/giây (mặc định: 60)
```

## 🎯 Chiến lược giao dịch

### Spot Bot Strategy

**Tín hiệu MUA (LONG):**
- RSI < 30 (oversold)
- SMA ngắn hạn cắt lên SMA dài hạn (golden cross)

**Tín hiệu BÁN:**
- RSI > 70 (overbought) 
- SMA ngắn hạn cắt xuống SMA dài hạn (death cross)
- Hoặc kích hoạt Stop Loss / Take Profit

### Futures Bot Strategy

**Tín hiệu MỞ LONG:**
- RSI < 30 (oversold)
- SMA ngắn hạn cắt lên SMA dài hạn

**Tín hiệu MỞ SHORT:**
- RSI > 70 (overbought)
- SMA ngắn hạn cắt xuống SMA dài hạn

**Đóng vị thế:**
- Tự động SL/TP cho mỗi vị thế
- Hoặc khi có tín hiệu ngược chiều

## 📊 Cấu trúc Project

```
predict_coin/
├── binance_spot_client.py      # Client API cho Spot
├── binance_futures_client.py   # Client API cho Futures
├── spot_trading_bot.py         # Bot giao dịch Spot
├── futures_trading_bot.py      # Bot giao dịch Futures
├── main.py                     # File chính chạy bot
├── config.py                   # Cấu hình chung
├── requirements.txt            # Dependencies
├── .env                        # API keys (không commit)
├── spot_bot.log               # Log file cho Spot bot
├── futures_bot.log            # Log file cho Futures bot
└── README.md                  # Tài liệu này
```

## ⚠️ Lưu ý quan trọng

### Rủi ro

- ⚠️ **CẢNH BÁO**: Giao dịch crypto có rủi ro cao, có thể mất toàn bộ vốn
- 🔵 **FUTURES**: Leverage làm tăng cả lợi nhuận và rủi ro
- 💡 **Khuyến nghị**: Luôn test trên TESTNET trước khi dùng tiền thật
- 📚 **Học hỏi**: Hiểu rõ chiến lược trước khi chạy bot
- 💰 **Quản lý vốn**: Chỉ giao dịch với số tiền bạn có thể mất

### Testnet vs Mainnet

**Testnet (Môi trường test):**
- ✅ Miễn phí, không rủi ro
- ✅ Lý tưởng để test chiến lược
- ⚠️ Testnet không phản ánh 100% mainnet
- 🔗 Binance Spot Testnet: https://testnet.binance.vision/
- 🔗 Binance Futures Testnet: https://testnet.binancefuture.com/

**Mainnet (Môi trường thật):**
- ⚠️ Dùng tiền thật, có rủi ro thật
- 🔒 Bảo mật API keys cẩn thận
- 📊 Theo dõi bot thường xuyên

### Bảo mật

- 🔐 **KHÔNG CHIA SẺ** API keys với ai
- 🔐 Giới hạn quyền API (không cần withdraw)
- 🔐 Sử dụng IP whitelist nếu có thể
- 🔐 File `.env` đã được thêm vào `.gitignore`

## 🔧 Tùy chỉnh nâng cao

### Thay đổi chiến lược

Chỉnh sửa trong `config.py`:

```python
# Cấu hình RSI
RSI_PERIOD = 14
RSI_OVERSOLD = 30
RSI_OVERBOUGHT = 70

# Cấu hình Moving Average
MA_SHORT_PERIOD = 10
MA_LONG_PERIOD = 30

# Quản lý rủi ro
STOP_LOSS_PERCENTAGE = 2.0
TAKE_PROFIT_PERCENTAGE = 3.0
```

### Thêm chiến lược mới

Bạn có thể thêm các chiến lược khác vào method `get_signals()` trong:
- `spot_trading_bot.py` (cho Spot)
- `futures_trading_bot.py` (cho Futures)

## 📝 Logs

Bot tự động ghi log vào:
- `spot_bot.log` - Log cho Spot trading
- `futures_bot.log` - Log cho Futures trading

Xem log realtime:
```bash
# PowerShell
Get-Content spot_bot.log -Wait
Get-Content futures_bot.log -Wait
```

## 🐛 Troubleshooting

### Lỗi kết nối API
```
❌ Lỗi kết nối Binance: Invalid API-key, IP, or permissions
```
**Giải pháp:**
- Kiểm tra API key và secret trong file `.env`
- Đảm bảo API có quyền Spot Trading / Futures Trading
- Kiểm tra IP whitelist (nếu có)

### Lỗi không đủ số dư
```
❌ Insufficient balance
```
**Giải pháp:**
- Kiểm tra số dư USDT trong tài khoản
- Giảm `trade_amount_usdt` trong code
- Đảm bảo có đủ margin cho futures

### Lỗi đặt lệnh
```
❌ Lỗi đặt lệnh: Filter failure: LOT_SIZE
```
**Giải pháp:**
- Điều chỉnh quantity (số lượng coin) phù hợp với symbol
- Kiểm tra min/max quantity của symbol trên Binance

## 📚 Tài liệu tham khảo

- [Binance API Documentation](https://binance-docs.github.io/apidocs/spot/en/)
- [python-binance Library](https://python-binance.readthedocs.io/)
- [Binance Futures API](https://binance-docs.github.io/apidocs/futures/en/)

## 📄 License

MIT License - Tự do sử dụng và chỉnh sửa

## 🤝 Contributing

Mọi đóng góp đều được chào đón! Hãy tạo Pull Request hoặc Issue nếu bạn có ý tưởng cải thiện.

---

**⚠️ DISCLAIMER**: Bot này chỉ mang tính chất học tập và tham khảo. Tác giả không chịu trách nhiệm về bất kỳ tổn thất tài chính nào phát sinh từ việc sử dụng bot này. Giao dịch crypto có rủi ro cao, hãy cẩn thận với số vốn của bạn!

Chỉnh sửa file `.env` để thay đổi cấu hình:

```env
# True = dùng Testnet (an toàn), False = Mainnet (giao dịch thật)
TESTNET=True

# Cặp giao dịch (BTC/USDT, ETH/USDT, v.v.)
SYMBOL=BTCUSDT

# Số lượng giao dịch
TRADE_QUANTITY=0.001

# Stop Loss (%)
STOP_LOSS_PERCENTAGE=2.0

# Take Profit (%)
TAKE_PROFIT_PERCENTAGE=3.0
```

## 📖 Sử dụng

### 🎨 Cách 1: Web UI Dashboard (Khuyên dùng!)

Chạy ứng dụng web với giao diện đẹp:

```bash
streamlit run app.py
```

Sau đó mở trình duyệt tại: http://localhost:8501

**Tính năng Web UI:**
- 📊 **Dashboard**: Xem số dư, biểu đồ giá, chỉ báo kỹ thuật
- 🤖 **Auto Trading**: Bật/tắt bot tự động với các chiến lược
- 📈 **Analysis**: Phân tích kỹ thuật chi tiết (RSI, MA)
- ⚙️ **Settings**: Xem và quản lý cấu hình

### 💻 Cách 2: Command Line (Terminal)

#### Test kết nối

Kiểm tra xem bot có kết nối được với Binance không:

```bash
python main.py --mode test
```

#### Xem thông tin thị trường

```bash
python main.py --mode info
```

#### Chạy bot

**Chiến lược RSI:**
```bash
python main.py --strategy rsi --interval 300
```

**Chiến lược Moving Average:**
```bash
python main.py --strategy ma --interval 300
```

**Chiến lược kết hợp (khuyên dùng):**
```bash
python main.py --strategy combined --interval 300
```

Tham số:
- `--strategy`: Loại chiến lược (rsi, ma, combined)
- `--interval`: Thời gian giữa các lần kiểm tra (giây), mặc định 300 (5 phút)

## 📊 Giải thích chiến lược

### 1. RSI Strategy
- **Mua:** Khi RSI < 30 (oversold - quá bán)
- **Bán:** Khi RSI > 70 (overbought - quá mua)

### 2. Moving Average Crossover
- **Mua:** Khi MA ngắn cắt lên MA dài (Golden Cross)
- **Bán:** Khi MA ngắn cắt xuống MA dài (Death Cross)

### 3. Combined Strategy
- **Strong Buy:** Cả RSI và MA đều cho tín hiệu mua
- **Strong Sell:** Cả RSI và MA đều cho tín hiệu bán
- **Weak Buy/Sell:** Chỉ một trong hai cho tín hiệu

## ⚠️ Lưu ý quan trọng

### 🧪 Testnet vs Mainnet

**Testnet (Khuyên dùng cho người mới):**
- ✅ An toàn, không mất tiền thật
- ✅ Test bot trước khi giao dịch thật
- ✅ Lấy testnet API: https://testnet.binance.vision/

**Mainnet (Giao dịch thật):**
- ⚠️ Sử dụng tiền thật
- ⚠️ Có rủi ro mất vốn
- ⚠️ Chỉ dùng khi đã test kỹ

### 🔒 Bảo mật

- ❌ **KHÔNG** commit file `.env` lên GitHub
- ❌ **KHÔNG** chia sẻ API keys với ai
- ✅ Bật IP whitelist trên Binance
- ✅ Chỉ bật quyền "Enable Spot & Margin Trading" (không cần Withdrawal)

### 💰 Quản lý rủi ro

- Bắt đầu với số tiền nhỏ
- Luôn đặt Stop Loss
- Không bỏ hết vốn vào một lệnh
- Theo dõi bot thường xuyên
- Không để bot chạy mà không giám sát

## 📁 Cấu trúc project

```
predict_coin/
├── main.py                 # File chính, chạy bot
├── trading_bot.py          # Logic bot giao dịch
├── binance_client.py       # Kết nối Binance API
├── strategy.py             # Các chiến lược giao dịch
├── config.py               # Cấu hình
├── requirements.txt        # Thư viện cần cài
├── .env.example           # Template cấu hình
├── .env                   # Cấu hình thật (không commit)
└── README.md              # Hướng dẫn này
```

## 🔧 Tùy chỉnh

### Thay đổi chiến lược

Chỉnh sửa file `strategy.py` để tạo chiến lược riêng:

```python
def my_custom_strategy(self, klines):
    # Logic của bạn ở đây
    return {
        'signal': 'BUY' | 'SELL' | 'HOLD',
        'price': current_price
    }
```

### Thêm indicators khác

Bot sử dụng thư viện `ta` (Technical Analysis), bạn có thể thêm:
- MACD
- Bollinger Bands
- Stochastic
- ATR
- v.v.

## 📝 Logs

Bot sẽ ghi log vào:
- Console (màn hình)
- File `trading_bot.log`

## ❓ Troubleshooting

**Lỗi kết nối API:**
- Kiểm tra API keys đúng chưa
- Kiểm tra IP có trong whitelist không
- Kiểm tra quyền API (cần Enable Spot Trading)

**Bot không giao dịch:**
- Kiểm tra `TEST_MODE=True` trong code
- Uncomment các dòng `place_market_*_order()` để giao dịch thật

**Lỗi "Insufficient balance":**
- Kiểm tra số dư tài khoản
- Giảm `TRADE_QUANTITY` trong file `.env`

## 📚 Tài liệu tham khảo

- [Binance API Documentation](https://binance-docs.github.io/apidocs/spot/en/)
- [Python-Binance Library](https://python-binance.readthedocs.io/)
- [Technical Analysis Library](https://technical-analysis-library-in-python.readthedocs.io/)

## ⚖️ Disclaimer

Bot này chỉ mang tính chất học tập và tham khảo. Tác giả không chịu trách nhiệm về bất kỳ khoản lỗ nào từ việc sử dụng bot này. Giao dịch cryptocurrency có rủi ro cao, hãy cân nhắc kỹ trước khi sử dụng.

---

**Made with ❤️ for Binance Traders**
