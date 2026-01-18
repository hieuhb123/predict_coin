import csv
import sys

sys.path.append('..')

from binance_futures_client import BinanceFuturesClient
client = BinanceFuturesClient()


def export(symbol='BTCUSDT', INTERVAL='1m'):
    data = client.get_klines(symbol=symbol, interval=INTERVAL, limit=1000)
    with open("data.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)

if __name__ == "__main__":
    export()