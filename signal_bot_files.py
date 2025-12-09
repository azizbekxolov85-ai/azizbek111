# ============================================
# 1. bot.py - Asosiy Bot Fayli
# ============================================

import os
import time
import ccxt
from telegram import Bot
from telegram.error import TelegramError
import asyncio
from datetime import datetime

# Environment variables
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
TARGET_CHAT_ID = os.getenv('TARGET_CHAT_ID')
EXCHANGE = os.getenv('EXCHANGE', 'binance')
SYMBOLS = os.getenv('SYMBOLS', 'BTC/USDT,ETH/USDT').split(',')
TIMEFRAMES = os.getenv('TIMEFRAMES', '5m,15m,1h').split(',')
INTERVAL_SEC = int(os.getenv('INTERVAL_SEC', '180'))

# Initialize exchange
exchange = getattr(ccxt, EXCHANGE)({'enableRateLimit': True})

# Initialize Telegram Bot
bot = Bot(token=TELEGRAM_BOT_TOKEN)

def calculate_rsi(prices, period=14):
    """Calculate RSI indicator"""
    if len(prices) < period:
        return 50
    
    deltas = [prices[i] - prices[i-1] for i in range(1, len(prices))]
    gains = [d if d > 0 else 0 for d in deltas]
    losses = [-d if d < 0 else 0 for d in deltas]
    
    avg_gain = sum(gains[-period:]) / period
    avg_loss = sum(losses[-period:]) / period
    
    if avg_loss == 0:
        return 100
    
    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    return rsi

def calculate_ema(prices, period):
    """Calculate EMA indicator"""
    if len(prices) < period:
        return sum(prices) / len(prices)
    
    multiplier = 2 / (period + 1)
    ema = sum(prices[:period]) / period
    
    for price in prices[period:]:
        ema = (price - ema) * multiplier + ema
    
    return ema

def analyze_market(symbol, timeframe):
    """Analyze market and generate signal"""
    try:
        # Fetch OHLCV data
        ohlcv = exchange.fetch_ohlcv(symbol, timeframe, limit=100)
        closes = [candle[4] for candle in ohlcv]
        
        # Calculate indicators
        current_price = closes[-1]
        rsi = calculate_rsi(closes)
        ema_20 = calculate_ema(closes, 20)
        ema_50 = calculate_ema(closes, 50)
        
        # Generate signal
        signal = None
        reason = []
        
        # RSI signals
        if rsi < 30:
            signal = "🟢 BUY"
            reason.append(f"RSI oversold ({rsi:.1f})")
        elif rsi > 70:
            signal = "🔴 SELL"
            reason.append(f"RSI overbought ({rsi:.1f})")
        
        # EMA crossover
        if ema_20 > ema_50 and not signal:
            signal = "🟢 BUY"
            reason.append("EMA bullish crossover")
        elif ema_20 < ema_50 and not signal:
            signal = "🔴 SELL"
            reason.append("EMA bearish crossover")
        
        if not signal:
            signal = "⚪️ NEUTRAL"
            reason.append("No clear signal")
        
        return {
            'symbol': symbol,
            'timeframe': timeframe,
            'signal': signal,
            'price': current_price,
            'rsi': rsi,
            'ema_20': ema_20,
            'ema_50': ema_50,
            'reason': ', '.join(reason)
        }
    
    except Exception as e:
        print(f"Error analyzing {symbol} on {timeframe}: {e}")
        return None

async def send_signal(analysis):
    """Send signal to Telegram"""
    if not analysis:
        return
    
    message = f"""
📊 <b>{analysis['symbol']}</b> | {analysis['timeframe']}

{analysis['signal']}

💰 Price: ${analysis['price']:.2f}
📈 RSI: {analysis['rsi']:.1f}
📉 EMA 20: ${analysis['ema_20']:.2f}
📉 EMA 50: ${analysis['ema_50']:.2f}

📝 Reason: {analysis['reason']}

⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
    
    try:
        await bot.send_message(
            chat_id=TARGET_CHAT_ID,
            text=message,
            parse_mode='HTML'
        )
        print(f"✅ Signal sent: {analysis['symbol']} {analysis['timeframe']}")
    except TelegramError as e:
        print(f"❌ Telegram error: {e}")

async def main():
    """Main loop"""
    print("🚀 Signal Bot Started!")
    print(f"Exchange: {EXCHANGE}")
    print(f"Symbols: {SYMBOLS}")
    print(f"Timeframes: {TIMEFRAMES}")
    print(f"Interval: {INTERVAL_SEC}s")
    print(f"Chat ID: {TARGET_CHAT_ID}")
    print("-" * 50)
    
    # Send startup message
    try:
        await bot.send_message(
            chat_id=TARGET_CHAT_ID,
            text="🤖 <b>Signal Bot Started!</b>\n\nBot is now monitoring the market...",
            parse_mode='HTML'
        )
    except TelegramError as e:
        print(f"❌ Failed to send startup message: {e}")
    
    while True:
        try:
            # Analyze all symbol-timeframe combinations
            for symbol in SYMBOLS:
                for timeframe in TIMEFRAMES:
                    analysis = analyze_market(symbol, timeframe)
                    if analysis and analysis['signal'] != "⚪️ NEUTRAL":
                        await send_signal(analysis)
                    
                    # Small delay between requests
                    await asyncio.sleep(2)
            
            print(f"✅ Scan completed at {datetime.now().strftime('%H:%M:%S')}")
            
            # Wait for next interval
            await asyncio.sleep(INTERVAL_SEC)
            
        except KeyboardInterrupt:
            print("\n👋 Bot stopped by user")
            break
        except Exception as e:
            print(f"❌ Error in main loop: {e}")
            await asyncio.sleep(60)

if __name__ == "__main__":
    asyncio.run(main())


# ============================================
# 2. requirements.txt
# ============================================
"""
python-telegram-bot==20.7
ccxt==4.2.25
requests==2.31.0
asyncio==3.4.3
"""


# ============================================
# 3. Dockerfile
# ============================================
"""
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY bot.py .

CMD ["python", "bot.py"]
"""


# ============================================
# 4. render.yaml (Render.com uchun)
# ============================================
"""
services:
  - type: worker
    name: signal-bot
    env: docker
    dockerfilePath: ./Dockerfile
    envVars:
      - key: TELEGRAM_BOT_TOKEN
        value: 8342924681:AAGEBRdVgWcBZDbIc7k9qaukFK01XTWrRac
      - key: TARGET_CHAT_ID
        value: YOUR_CHAT_ID_HERE
      - key: EXCHANGE
        value: binance
      - key: SYMBOLS
        value: BTC/USDT,ETH/USDT
      - key: TIMEFRAMES
        value: 5m,15m,1h
      - key: INTERVAL_SEC
        value: 180
"""


# ============================================
# 5. docker-compose.yml (VPS uchun)
# ============================================
"""
version: '3.8'

services:
  signal-bot:
    build: .
    container_name: signal-bot
    restart: unless-stopped
    env_file:
      - .env
    environment:
      - EXCHANGE=${EXCHANGE}
      - SYMBOLS=${SYMBOLS}
      - TIMEFRAMES=${TIMEFRAMES}
      - INTERVAL_SEC=${INTERVAL_SEC}
      - TELEGRAM_BOT_TOKEN=${TELEGRAM_BOT_TOKEN}
      - TARGET_CHAT_ID=${TARGET_CHAT_ID}
"""


# ============================================
# 6. .env (VPS uchun - Maxfiy!)
# ============================================
"""
TELEGRAM_BOT_TOKEN=8342924681:AAGEBRdVgWcBZDbIc7k9qaukFK01XTWrRac
TARGET_CHAT_ID=YOUR_CHAT_ID_HERE
EXCHANGE=binance
SYMBOLS=BTC/USDT,ETH/USDT
TIMEFRAMES=5m,15m,1h
INTERVAL_SEC=180
"""