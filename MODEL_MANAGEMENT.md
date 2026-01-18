# Quản Lý ML Models

## Tổng Quan

Bot đã được cập nhật để **LƯU và TÁI SỬ DỤNG** các ML models (LSTM + XGBoost), không cần train lại mỗi lần chạy.

## Tính Năng

### 1. **Tự Động Lưu Models**
- Sau khi train xong, models sẽ tự động được lưu vào thư mục `models/`
- File được lưu:
  - `models/lstm_model_BTCUSDT.h5` - LSTM model
  - `models/xgb_model_BTCUSDT.pkl` - XGBoost model
  - `models/scaler_BTCUSDT.pkl` - MinMaxScaler

### 2. **Tự Động Load Models**
- Khi khởi động bot, nếu đã có models được lưu trước đó → tự động load
- **KHÔNG CẦN train lại**, tiết kiệm thời gian và tài nguyên
- Nếu chưa có models → train lần đầu tiên

### 3. **Retrain Định Kỳ**
- Mặc định: retrain sau **24 giờ**
- Đảm bảo models luôn cập nhật với dữ liệu thị trường mới
- Có thể thay đổi trong code: `self.should_retrain(hours=24)`

### 4. **Force Retrain**
- Dùng khi muốn train lại ngay lập tức
```python
bot = FuturesTradingBot(...)
bot.force_retrain()  # Train lại với dữ liệu mới
```

### 5. **Xóa Models**
- Dùng khi muốn train lại từ đầu
```python
bot.delete_models()  # Xóa tất cả models đã lưu
```

## Quy Trình Hoạt Động

### Lần Đầu Tiên Chạy Bot:
```
1. Kiểm tra thư mục models/ → KHÔNG TÌM THẤY
2. Log: "Chua co models, training ML models LAN DAU..."
3. Train LSTM + XGBoost (mất ~30-60 giây)
4. Lưu models vào models/
5. Bắt đầu trading với models đã train
```

### Lần Sau Chạy Bot (trong vòng 24h):
```
1. Kiểm tra thư mục models/ → TÌM THẤY
2. Log: "Da load LSTM model", "Da load XGBoost model"
3. Log: "Models da duoc load, KHONG CAN train lai!"
4. Bắt đầu trading NGAY LẬP TỨC (không mất thời gian train)
```

### Sau 24 Giờ:
```
1. Kiểm tra models → đã cũ hơn 24 giờ
2. Log: "Model da cu hon 24 gio, nen retrain"
3. Train lại với dữ liệu mới
4. Lưu models mới
5. Tiếp tục trading
```

## Log Mẫu

### Lần đầu tiên (chưa có models):
```
2025-11-13 10:00:00 - INFO - Chua co models, se train lan dau tien
2025-11-13 10:00:05 - INFO - Chua co models, training ML models LAN DAU...
2025-11-13 10:00:05 - INFO - ============================================================
2025-11-13 10:00:05 - INFO - BAT DAU TRAIN MODELS...
2025-11-13 10:00:05 - INFO - ============================================================
2025-11-13 10:00:10 - INFO - Training LSTM model...
2025-11-13 10:00:40 - INFO - ✓ LSTM model trained successfully
2025-11-13 10:00:41 - INFO - Training XGBoost model...
2025-11-13 10:00:45 - INFO - ✓ XGBoost model trained successfully
2025-11-13 10:00:45 - INFO - Da luu LSTM model: models/lstm_model_BTCUSDT.h5
2025-11-13 10:00:45 - INFO - Da luu XGBoost model: models/xgb_model_BTCUSDT.pkl
2025-11-13 10:00:45 - INFO - Da luu Scaler: models/scaler_BTCUSDT.pkl
2025-11-13 10:00:45 - INFO - ============================================================
2025-11-13 10:00:45 - INFO - TRAIN MODELS HOAN TAT VA DA LUU!
2025-11-13 10:00:45 - INFO - ============================================================
```

### Lần sau (đã có models):
```
2025-11-13 15:00:00 - INFO - Da load LSTM model: models/lstm_model_BTCUSDT.h5
2025-11-13 15:00:00 - INFO - Da load XGBoost model: models/xgb_model_BTCUSDT.pkl
2025-11-13 15:00:00 - INFO - Da load Scaler: models/scaler_BTCUSDT.pkl
2025-11-13 15:00:00 - INFO - ==> Models da duoc load, KHONG CAN train lai!
2025-11-13 15:00:00 - INFO - Model van con moi (5.2 gio), khong can retrain
2025-11-13 15:00:01 - INFO - BOT FUTURES DANG CHAY...
```

## Lợi Ích

✅ **Tiết kiệm thời gian**: Không cần train lại mỗi lần chạy bot  
✅ **Tiết kiệm tài nguyên**: Không tốn CPU/RAM để train  
✅ **Khởi động nhanh**: Bot sẵn sàng trading ngay lập tức  
✅ **Cập nhật định kỳ**: Models được refresh sau 24h  
✅ **Linh hoạt**: Có thể force retrain hoặc xóa models bất cứ lúc nào  

## Cấu Trúc Thư Mục

```
predict_coin/
├── models/                          # Thư mục lưu ML models (auto-generated)
│   ├── lstm_model_BTCUSDT.h5       # LSTM model
│   ├── xgb_model_BTCUSDT.pkl       # XGBoost model
│   └── scaler_BTCUSDT.pkl          # MinMaxScaler
├── futures_trading_bot.py
├── main.py
└── ...
```

## Best Practices

1. **Không commit models vào Git**: Models đã được thêm vào `.gitignore`
2. **Backup models định kỳ**: Nếu models hoạt động tốt, hãy backup
3. **Monitor performance**: Nếu models kém → xóa và retrain
4. **Retrain sau sự kiện lớn**: Tin tức quan trọng → nên force retrain

## Tuỳ Chỉnh

### Thay đổi thời gian retrain:
```python
# Trong get_signals(), dòng 485:
elif self.use_ml and self.model_trained and self.should_retrain(hours=12):  # 12 giờ thay vì 24
```

### Disable auto-load models:
```python
# Comment dòng load_models() trong __init__
# self.load_models()  # Bỏ dòng này
```

### Force retrain mỗi lần chạy:
```python
# Trong main, trước bot.run():
bot.delete_models()  # Xóa models cũ
bot.run()  # Sẽ train lại từ đầu
```
