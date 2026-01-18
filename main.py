"""
Main Trading Bot Manager - Quản lý và chạy cả Spot và Futures bot
"""
import argparse
import logging
import sys
from spot_trading_bot import SpotTradingBot
from futures_trading_bot import FuturesTradingBot
import config

# Cấu hình logging với StreamHandler để hiển thị ra console
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('trading_bot.log'),
        logging.StreamHandler(sys.stdout)  # Explicitly use stdout
    ],
    force=True
)
logger = logging.getLogger(__name__)


def run_spot_bot():
    """Chạy bot Spot"""
    logger.info("=" * 60)
    logger.info("KHOI DONG SPOT TRADING BOT")
    logger.info("=" * 60)
    
    bot = SpotTradingBot(
        symbol=config.SYMBOL,
        interval='5m',
        trade_amount_usdt=20
    )
    
    bot.run(check_interval=60)


def run_futures_bot():
    """Chạy bot Futures"""
    logger.info("=" * 60)
    logger.info("KHOI DONG FUTURES TRADING BOT")
    logger.info("=" * 60)
    
    bot = FuturesTradingBot(
        symbol=config.SYMBOL,
        interval='5m',
        trade_amount_usdt=20,
        leverage=5
    )
    
    bot.run(check_interval=60)


def main():
    parser = argparse.ArgumentParser(description='Binance Trading Bot Manager')
    parser.add_argument(
        '--mode',
        type=str,
        choices=['spot', 'futures', 'both'],
        default='spot',
        help='Chọn chế độ giao dịch: spot, futures, hoặc both'
    )
    parser.add_argument(
        '--symbol',
        type=str,
        default='BTCUSDT',
        help='Cặp giao dịch (VD: BTCUSDT, ETHUSDT)'
    )
    parser.add_argument(
        '--interval',
        type=str,
        default='5m',
        help='Khung thời gian phân tích (1m, 5m, 15m, 1h, etc.)'
    )
    parser.add_argument(
        '--amount',
        type=float,
        default=20,
        help='Số tiền USDT mỗi lệnh'
    )
    parser.add_argument(
        '--leverage',
        type=int,
        default=5,
        help='Đòn bẩy cho futures (chỉ dùng khi mode=futures)'
    )
    parser.add_argument(
        '--check-interval',
        type=int,
        default=60,
        help='Thời gian giữa các lần kiểm tra (giây)'
    )
    
    args = parser.parse_args()
    
    # In thông tin cấu hình
    logger.info("=" * 60)
    logger.info("CAU HINH BOT")
    logger.info("=" * 60)
    logger.info(f"Symbol: {args.symbol}")
    logger.info(f"Interval: {args.interval}")
    logger.info(f"Amount: {args.amount} USDT")
    logger.info(f"Check Interval: {args.check_interval} giay")
    logger.info(f"Testnet: {config.TESTNET}")
    
    if args.mode == 'spot':
        logger.info(f"Mode: SPOT")
        logger.info("=" * 60)
        
        bot = SpotTradingBot(
            symbol=args.symbol,
            interval=args.interval,
            trade_amount_usdt=args.amount
        )
        bot.run(check_interval=args.check_interval)
        
    elif args.mode == 'futures':
        logger.info(f"Mode: FUTURES")
        logger.info(f"Leverage: {args.leverage}x")
        logger.info("=" * 60)
        
        bot = FuturesTradingBot(
            symbol=args.symbol,
            interval=args.interval,
            trade_amount_usdt=args.amount,
            leverage=args.leverage
        )
        bot.run(check_interval=args.check_interval)
        
    elif args.mode == 'both':
        logger.warning("Che do 'both' chua duoc ho tro trong phien ban nay")
        logger.info("Vui long chay bot Spot va Futures trong 2 terminal rieng biet")
        logger.info("   Terminal 1: python main.py --mode spot")
        logger.info("   Terminal 2: python main.py --mode futures")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.info("\nDa nhan tin hieu dung tu nguoi dung")
        logger.info("Tat bot...")
    except Exception as e:
        logger.error(f"Loi: {e}")
