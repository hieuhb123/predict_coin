"""
Trading Bot UI - Giao diện PyQt6 cho Futures Trading Bot
"""
import sys
import logging
from datetime import datetime
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QLineEdit, QComboBox, QTextEdit, QGroupBox,
    QGridLayout, QSpinBox, QDoubleSpinBox, QTabWidget, QTableWidget,
    QTableWidgetItem, QHeaderView, QMessageBox, QProgressBar
)
from PyQt6.QtCore import QThread, pyqtSignal, Qt, QTimer
from PyQt6.QtGui import QFont, QColor, QPalette
import pyqtgraph as pg
from futures_trading_bot import FuturesTradingBot
from binance_futures_client import BinanceFuturesClient
import config
import pandas as pd


class BotWorker(QThread):
    """Worker thread để chạy bot"""
    log_signal = pyqtSignal(str, str)  # message, level
    status_signal = pyqtSignal(dict)  # position info
    error_signal = pyqtSignal(str)
    
    def __init__(self, bot):
        super().__init__()
        self.bot = bot
        self.is_running = False
        
    def run(self):
        """Chạy bot trong thread riêng"""
        try:
            self.is_running = True
            self.bot.is_running = True
            
            # Override logger để gửi log về UI
            handler = UILogHandler(self.log_signal)
            handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
            logging.getLogger().addHandler(handler)
            
            # Chạy bot
            self.bot.run(check_interval=60)
            
        except Exception as e:
            self.error_signal.emit(str(e))
        finally:
            self.is_running = False
            
    def stop(self):
        """Dừng bot"""
        self.is_running = False
        if self.bot:
            self.bot.stop()


class UILogHandler(logging.Handler):
    """Custom log handler để gửi log về UI"""
    def __init__(self, signal):
        super().__init__()
        self.signal = signal
        
    def emit(self, record):
        msg = self.format(record)
        level = record.levelname
        self.signal.emit(msg, level)


class TradingBotUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.bot = None
        self.worker = None
        self.price_history = []
        self.time_history = []
        self.client = BinanceFuturesClient()  # Client để lấy dữ liệu chart
        self.init_ui()
        # Load initial chart data
        self.load_chart_data()
        
    def init_ui(self):
        """Khởi tạo giao diện"""
        self.setWindowTitle("Futures Trading Bot - AI ML Ensemble")
        self.setGeometry(100, 100, 1400, 900)
        
        # Style
        self.setStyleSheet("""
            QMainWindow {
                background-color: #1e1e1e;
            }
            QGroupBox {
                color: #ffffff;
                border: 2px solid #3d3d3d;
                border-radius: 5px;
                margin-top: 10px;
                font-weight: bold;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
            QLabel {
                color: #ffffff;
            }
            QPushButton {
                background-color: #0e639c;
                color: white;
                border: none;
                padding: 8px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #1177bb;
            }
            QPushButton:pressed {
                background-color: #0d5689;
            }
            QPushButton:disabled {
                background-color: #3d3d3d;
                color: #888888;
            }
            QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {
                background-color: #2d2d2d;
                color: #ffffff;
                border: 1px solid #3d3d3d;
                padding: 5px;
                border-radius: 3px;
            }
            QTextEdit {
                background-color: #1e1e1e;
                color: #00ff00;
                border: 1px solid #3d3d3d;
                font-family: 'Consolas', 'Courier New', monospace;
            }
            QTableWidget {
                background-color: #2d2d2d;
                color: #ffffff;
                border: 1px solid #3d3d3d;
                gridline-color: #3d3d3d;
            }
            QHeaderView::section {
                background-color: #3d3d3d;
                color: #ffffff;
                padding: 5px;
                border: 1px solid #1e1e1e;
            }
        """)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QVBoxLayout()
        central_widget.setLayout(main_layout)
        
        # Title
        title_label = QLabel("🤖 FUTURES TRADING BOT - AI ENSEMBLE (LSTM + XGBoost + GARCH)")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title_label.setFont(title_font)
        main_layout.addWidget(title_label)
        
        # Top section: Config + Status
        top_layout = QHBoxLayout()
        main_layout.addLayout(top_layout)
        
        # Config group
        config_group = self.create_config_section()
        top_layout.addWidget(config_group)
        
        # Status group
        status_group = self.create_status_section()
        top_layout.addWidget(status_group)
        
        # Tabs
        tabs = QTabWidget()
        main_layout.addWidget(tabs)
        
        # Tab 1: Chart + Logs
        tab1 = QWidget()
        tab1_layout = QVBoxLayout()
        tab1.setLayout(tab1_layout)
        
        # Price chart
        self.chart_widget = pg.PlotWidget()
        self.chart_widget.setBackground('#1e1e1e')
        self.chart_widget.setTitle("Price Chart", color='w', size='12pt')
        self.chart_widget.setLabel('left', 'Price (USDT)', color='w')
        self.chart_widget.setLabel('bottom', 'Time', color='w')
        self.chart_widget.showGrid(x=True, y=True, alpha=0.3)
        self.price_line = self.chart_widget.plot([], [], pen=pg.mkPen(color='y', width=2))
        tab1_layout.addWidget(self.chart_widget)
        
        # Logs
        log_label = QLabel("📋 Bot Logs:")
        log_label.setStyleSheet("font-weight: bold; font-size: 12pt;")
        tab1_layout.addWidget(log_label)
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(200)
        tab1_layout.addWidget(self.log_text)
        
        tabs.addTab(tab1, "📈 Chart & Logs")
        
        # Tab 2: Trade History
        tab2 = QWidget()
        tab2_layout = QVBoxLayout()
        tab2.setLayout(tab2_layout)
        
        self.trade_table = QTableWidget()
        self.trade_table.setColumnCount(7)
        self.trade_table.setHorizontalHeaderLabels([
            "Time", "Type", "Entry", "Exit", "P&L %", "P&L USDT", "Status"
        ])
        self.trade_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        tab2_layout.addWidget(self.trade_table)
        
        tabs.addTab(tab2, "📊 Trade History")
        
        # Tab 3: Model Info
        tab3 = QWidget()
        tab3_layout = QVBoxLayout()
        tab3.setLayout(tab3_layout)
        
        self.model_info = QTextEdit()
        self.model_info.setReadOnly(True)
        self.model_info.setStyleSheet("color: #00ffff;")
        tab3_layout.addWidget(self.model_info)
        
        tabs.addTab(tab3, "🧠 ML Models")
        
        # Status bar
        self.statusBar().showMessage("Ready")
        
        # Start price update timer (luôn chạy, không cần START bot)
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_status)
        self.update_timer.start(2000)  # Update every 2 seconds
        
    def create_config_section(self):
        """Tạo phần cấu hình"""
        group = QGroupBox("⚙️ Bot Configuration")
        layout = QGridLayout()
        
        # Symbol
        layout.addWidget(QLabel("Symbol:"), 0, 0)
        self.symbol_input = QComboBox()
        self.symbol_input.addItems(["BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT"])
        self.symbol_input.currentTextChanged.connect(self.on_symbol_changed)
        layout.addWidget(self.symbol_input, 0, 1)
        
        # Interval
        layout.addWidget(QLabel("Interval:"), 1, 0)
        self.interval_input = QComboBox()
        self.interval_input.addItems(["1m", "3m", "5m", "15m", "30m", "1h"])
        self.interval_input.setCurrentText("5m")
        self.interval_input.currentTextChanged.connect(self.on_interval_changed)
        layout.addWidget(self.interval_input, 1, 1)
        
        # Amount
        layout.addWidget(QLabel("Trade Amount (USDT):"), 2, 0)
        self.amount_input = QDoubleSpinBox()
        self.amount_input.setRange(10, 10000)
        self.amount_input.setValue(20)
        self.amount_input.setSingleStep(10)
        layout.addWidget(self.amount_input, 2, 1)
        
        # Leverage
        layout.addWidget(QLabel("Leverage:"), 3, 0)
        self.leverage_input = QSpinBox()
        self.leverage_input.setRange(1, 125)
        self.leverage_input.setValue(5)
        layout.addWidget(self.leverage_input, 3, 1)
        
        # Check interval
        layout.addWidget(QLabel("Check Interval (sec):"), 4, 0)
        self.check_interval_input = QSpinBox()
        self.check_interval_input.setRange(10, 300)
        self.check_interval_input.setValue(60)
        self.check_interval_input.setSingleStep(10)
        layout.addWidget(self.check_interval_input, 4, 1)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        self.start_btn = QPushButton("▶ START BOT")
        self.start_btn.clicked.connect(self.start_bot)
        self.start_btn.setStyleSheet("background-color: #28a745;")
        button_layout.addWidget(self.start_btn)
        
        self.stop_btn = QPushButton("⏹ STOP BOT")
        self.stop_btn.clicked.connect(self.stop_bot)
        self.stop_btn.setEnabled(False)
        self.stop_btn.setStyleSheet("background-color: #dc3545;")
        button_layout.addWidget(self.stop_btn)
        
        layout.addLayout(button_layout, 5, 0, 1, 2)
        
        # Force retrain button
        self.retrain_btn = QPushButton("🔄 RETRAIN MODELS")
        self.retrain_btn.clicked.connect(self.force_retrain)
        self.retrain_btn.setEnabled(False)
        layout.addWidget(self.retrain_btn, 6, 0, 1, 2)
        
        group.setLayout(layout)
        return group
        
    def create_status_section(self):
        """Tạo phần hiển thị trạng thái"""
        group = QGroupBox("📊 Bot Status")
        layout = QGridLayout()
        
        # Status
        layout.addWidget(QLabel("Status:"), 0, 0)
        self.status_label = QLabel("⚪ STOPPED")
        self.status_label.setStyleSheet("font-weight: bold; font-size: 14pt; color: #ff6b6b;")
        layout.addWidget(self.status_label, 0, 1)
        
        # Current price
        layout.addWidget(QLabel("Current Price:"), 1, 0)
        self.price_label = QLabel("$0.00")
        self.price_label.setStyleSheet("font-size: 12pt; color: #00ff00;")
        layout.addWidget(self.price_label, 1, 1)
        
        # Position
        layout.addWidget(QLabel("Position:"), 2, 0)
        self.position_label = QLabel("None")
        self.position_label.setStyleSheet("font-size: 12pt; color: #888888;")
        layout.addWidget(self.position_label, 2, 1)
        
        # Entry price
        layout.addWidget(QLabel("Entry Price:"), 3, 0)
        self.entry_label = QLabel("$0.00")
        self.entry_label.setStyleSheet("font-size: 12pt;")
        layout.addWidget(self.entry_label, 3, 1)
        
        # P&L
        layout.addWidget(QLabel("Unrealized P&L:"), 4, 0)
        self.pnl_label = QLabel("0.00% ($0.00)")
        self.pnl_label.setStyleSheet("font-size: 14pt; font-weight: bold; color: #888888;")
        layout.addWidget(self.pnl_label, 4, 1)
        
        # Balance
        layout.addWidget(QLabel("Balance:"), 5, 0)
        self.balance_label = QLabel("$0.00 USDT")
        self.balance_label.setStyleSheet("font-size: 12pt; color: #ffd700;")
        layout.addWidget(self.balance_label, 5, 1)
        
        # ML Signal
        layout.addWidget(QLabel("ML Signal:"), 6, 0)
        self.signal_label = QLabel("HOLD")
        self.signal_label.setStyleSheet("font-size: 12pt; color: #888888;")
        layout.addWidget(self.signal_label, 6, 1)
        
        # Progress bar for confidence
        layout.addWidget(QLabel("Confidence:"), 7, 0)
        self.confidence_bar = QProgressBar()
        self.confidence_bar.setMaximum(100)
        self.confidence_bar.setValue(0)
        self.confidence_bar.setStyleSheet("""
            QProgressBar {
                border: 1px solid #3d3d3d;
                border-radius: 3px;
                text-align: center;
                background-color: #2d2d2d;
                color: white;
            }
            QProgressBar::chunk {
                background-color: #0e639c;
            }
        """)
        layout.addWidget(self.confidence_bar, 7, 1)
        
        group.setLayout(layout)
        return group
        
    def start_bot(self):
        """Khởi động bot"""
        try:
            # Tạo bot instance
            symbol = self.symbol_input.currentText()
            interval = self.interval_input.currentText()
            amount = self.amount_input.value()
            leverage = self.leverage_input.value()
            
            self.log_message(f"Initializing bot: {symbol}, {interval}, ${amount}, {leverage}x", "INFO")
            
            self.bot = FuturesTradingBot(
                symbol=symbol,
                interval=interval,
                trade_amount_usdt=amount,
                leverage=leverage,
                use_ml=True
            )
            
            # Tạo worker thread
            self.worker = BotWorker(self.bot)
            self.worker.log_signal.connect(self.log_message)
            self.worker.error_signal.connect(self.show_error)
            
            # Start worker
            self.worker.start()
            
            # Update UI
            self.start_btn.setEnabled(False)
            self.stop_btn.setEnabled(True)
            self.retrain_btn.setEnabled(True)
            self.status_label.setText("🟢 RUNNING")
            self.status_label.setStyleSheet("font-weight: bold; font-size: 14pt; color: #28a745;")
            self.statusBar().showMessage("Bot started successfully!")
            
        except Exception as e:
            self.show_error(f"Failed to start bot: {str(e)}")
            
    def stop_bot(self):
        """Dừng bot"""
        try:
            if self.worker and self.worker.isRunning():
                self.worker.stop()
                self.worker.wait()
                
            self.start_btn.setEnabled(True)
            self.stop_btn.setEnabled(False)
            self.retrain_btn.setEnabled(False)
            self.status_label.setText("⚪ STOPPED")
            self.status_label.setStyleSheet("font-weight: bold; font-size: 14pt; color: #ff6b6b;")
            self.statusBar().showMessage("Bot stopped")
            
            self.log_message("Bot stopped by user", "INFO")
            
        except Exception as e:
            self.show_error(f"Error stopping bot: {str(e)}")
            
    def load_chart_data(self):
        """Load dữ liệu chart ban đầu"""
        try:
            symbol = self.symbol_input.currentText()
            interval = self.interval_input.currentText()
            
            self.log_message(f"Loading chart data for {symbol} ({interval})...", "INFO")
            
            # Clear old data trước khi load mới
            self.price_history = []
            self.time_history = []
            
            # Lấy 1000 nến gần nhất
            klines = self.client.get_klines(
                symbol=symbol,
                interval=interval,
                limit=1000
            )
            
            if klines:
                df = pd.DataFrame(klines)
                
                # Populate chart data
                for idx, row in df.iterrows():
                    self.time_history.append(row['timestamp'] / 1000) 
                    self.price_history.append(row['close'])
                
                # Update chart
                self.price_line.setData(self.time_history, self.price_history)
                
                # Update current price
                current_price = self.price_history[-1]
                self.price_label.setText(f"${current_price:.2f}")
                
                self.log_message(f"Loaded {len(self.price_history)} candles", "INFO")
            else:
                self.log_message("Failed to load chart data", "ERROR")
                
        except Exception as e:
            self.log_message(f"Error loading chart: {str(e)}", "ERROR")
            import traceback
            self.log_message(traceback.format_exc(), "ERROR")
            
    def on_symbol_changed(self, symbol):
        """Xử lý khi đổi symbol"""
        self.load_chart_data()
        
    def on_interval_changed(self, interval):
        """Xử lý khi đổi interval"""
        self.load_chart_data()
            
    def force_retrain(self):
        """Force retrain models"""
        if self.bot:
            reply = QMessageBox.question(
                self, 'Confirm Retrain',
                'Are you sure you want to retrain ML models? This may take 30-60 seconds.',
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            
            if reply == QMessageBox.StandardButton.Yes:
                self.log_message("Force retraining models...", "INFO")
                success = self.bot.force_retrain()
                if success:
                    self.log_message("Models retrained successfully!", "INFO")
                    QMessageBox.information(self, "Success", "Models retrained successfully!")
                else:
                    self.show_error("Failed to retrain models")
                    
    def update_status(self):
        """Cập nhật trạng thái hiển thị"""
        try:
            # Update price (luôn cập nhật dù bot có chạy hay không)
            symbol = self.symbol_input.currentText()
            
            # Tránh lỗi khi đổi symbol
            try:
                current_price = self.client.get_current_price(symbol)
            except Exception as e:
                # Nếu lỗi, bỏ qua lần update này
                return
            
            if current_price:
                self.price_label.setText(f"${current_price:.2f}")
                
                # Update chart (chỉ append, không load lại toàn bộ)
                current_time = datetime.now().timestamp()
                self.time_history.append(current_time)
                self.price_history.append(current_price)
                
                # Keep last 1000 points
                if len(self.time_history) > 1000:
                    self.time_history = self.time_history[-1000:]
                    self.price_history = self.price_history[-1000:]
                
                self.price_line.setData(self.time_history, self.price_history)
            
            # Nếu bot đang chạy, cập nhật thêm thông tin position
            if not self.bot:
                return
            
            # Update position
            position = self.bot.position
            if position:
                self.position_label.setText(position)
                if position == 'LONG':
                    self.position_label.setStyleSheet("font-size: 12pt; color: #28a745; font-weight: bold;")
                else:
                    self.position_label.setStyleSheet("font-size: 12pt; color: #dc3545; font-weight: bold;")
                
                # Update entry price
                self.entry_label.setText(f"${self.bot.entry_price:.2f}")
                
                # Update P&L
                profit_pct, profit_usdt = self.bot.calculate_pnl()
                self.pnl_label.setText(f"{profit_pct:.2f}% (${profit_usdt:.2f})")
                
                if profit_pct > 0:
                    self.pnl_label.setStyleSheet("font-size: 14pt; font-weight: bold; color: #28a745;")
                elif profit_pct < 0:
                    self.pnl_label.setStyleSheet("font-size: 14pt; font-weight: bold; color: #dc3545;")
            else:
                self.position_label.setText("None")
                self.position_label.setStyleSheet("font-size: 12pt; color: #888888;")
                self.entry_label.setText("$0.00")
                self.pnl_label.setText("0.00% ($0.00)")
                self.pnl_label.setStyleSheet("font-size: 14pt; font-weight: bold; color: #888888;")
            
            # Update balance
            balance = self.bot.client.get_futures_balance('USDT')
            if balance:
                self.balance_label.setText(f"${float(balance['available']):.2f} USDT")
            
            # Update ML signal and confidence (nếu có dữ liệu)
            if hasattr(self.bot, 'last_signal'):
                signal = self.bot.last_signal
                self.signal_label.setText(signal)
                
                # Màu sắc theo signal
                if signal == 'BUY':
                    self.signal_label.setStyleSheet("font-size: 12pt; color: #28a745; font-weight: bold;")
                elif signal == 'SELL':
                    self.signal_label.setStyleSheet("font-size: 12pt; color: #dc3545; font-weight: bold;")
                else:
                    self.signal_label.setStyleSheet("font-size: 12pt; color: #888888;")
            
            if hasattr(self.bot, 'last_confidence'):
                confidence = int(self.bot.last_confidence * 100)
                self.confidence_bar.setValue(confidence)
                
        except Exception as e:
            pass
            
    def log_message(self, message, level):
        """Hiển thị log message"""
        color_map = {
            'INFO': '#00ff00',
            'WARNING': '#ffaa00',
            'ERROR': '#ff0000',
            'DEBUG': '#00aaff'
        }
        
        color = color_map.get(level, '#ffffff')
        formatted_msg = f'<span style="color: {color};">{message}</span>'
        self.log_text.append(formatted_msg)
        
        # Auto scroll
        scrollbar = self.log_text.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
        
    def show_error(self, error_message):
        """Hiển thị lỗi"""
        QMessageBox.critical(self, "Error", error_message)
        self.log_message(f"ERROR: {error_message}", "ERROR")
        
    def closeEvent(self, event):
        """Xử lý khi đóng cửa sổ"""
        if self.worker and self.worker.isRunning():
            reply = QMessageBox.question(
                self, 'Confirm Exit',
                'Bot is still running. Do you want to stop it and exit?',
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            
            if reply == QMessageBox.StandardButton.Yes:
                self.stop_bot()
                event.accept()
            else:
                event.ignore()
        else:
            event.accept()


def main():
    app = QApplication(sys.argv)
    
    # Set application style
    app.setStyle('Fusion')
    
    # Dark palette
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(30, 30, 30))
    palette.setColor(QPalette.ColorRole.WindowText, Qt.GlobalColor.white)
    palette.setColor(QPalette.ColorRole.Base, QColor(45, 45, 45))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor(30, 30, 30))
    palette.setColor(QPalette.ColorRole.ToolTipBase, Qt.GlobalColor.white)
    palette.setColor(QPalette.ColorRole.ToolTipText, Qt.GlobalColor.white)
    palette.setColor(QPalette.ColorRole.Text, Qt.GlobalColor.white)
    palette.setColor(QPalette.ColorRole.Button, QColor(45, 45, 45))
    palette.setColor(QPalette.ColorRole.ButtonText, Qt.GlobalColor.white)
    palette.setColor(QPalette.ColorRole.BrightText, Qt.GlobalColor.red)
    palette.setColor(QPalette.ColorRole.Link, QColor(42, 130, 218))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(42, 130, 218))
    palette.setColor(QPalette.ColorRole.HighlightedText, Qt.GlobalColor.black)
    app.setPalette(palette)
    
    window = TradingBotUI()
    window.show()
    
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
