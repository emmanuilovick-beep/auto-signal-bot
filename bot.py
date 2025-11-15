# bot.py
import telebot
import yfinance as yf
import time
from datetime import datetime
import pytz
from apscheduler.schedulers.background import BackgroundScheduler
import httpx

# === ТВОИ ДАННЫЕ (ВСЁ ВСТАВЛЕНО) ===
BOT_TOKEN = "8430719859:AAGOGqHICCM8PJ8W7hKntWLuE5bhok1PQX4"
ALLOWED_USER_ID = 654171977
XAI_API_KEY = "xai-f7KEnaQfI8j2TQRovgrPOeoypzuknOeDORX4dyuz1MbDIDFrev14lxYpCOk2YImpcTNH8FPNpwyTqYEf"

bot = telebot.TeleBot(BOT_TOKEN)
scheduler = BackgroundScheduler(timezone="Europe/Chisinau")

PAIRS = {
    "EUR/USD": "EURUSD=X",
    "USD/JPY": "USDJPY=X",
    "GBP/USD": "GBPUSD=X",
    "AUD/USD": "AUDUSD=X",
    "USD/CHF": "USDCHF=X"
}

def is_allowed(user_id):
    return user_id == ALLOWED_USER_ID

def get_price(pair_symbol):
    try:
        ticker = yf.Ticker(pair_symbol)
        data = ticker.history(period="1d", interval="1m")
        if not data.empty:
            return round(float(data['Close'].iloc[-1]), 5)
        return None
    except:
        return None

def ai_predict(pair, price):
    try:
        prompt = f"Пара: {pair}, Цена: {price}. Дай сигнал: LONG или SHORT. Вероятность %. Вход, тейк (+30 пипсов), стоп (-10 пипсов). Кратко."
        response = httpx.post(
            "https://api.x.ai/v1/chat/completions",
            headers={"Authorization": f"Bearer {XAI_API_KEY}"},
            json={
                "model": "grok-beta",
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 100
            }
        )
        return response.json()['choices'][0]['message']['content']
    except Exception as e:
        return f"ИИ не отвечает: {str(e)[:50]}"

def send_auto_signal():
    now = datetime.now(pytz.timezone('Europe/Chisinau'))
    if not (8 <= now.hour < 23):
        return
    for pair_name, pair_symbol in PAIRS.items():
        price = get_price(pair_symbol)
        if not price:
            continue
        signal = ai_predict(pair_name, price)
        if "LONG" in signal or "SHORT" in signal:
            message = f"{now.strftime('%H:%M EET')} | СИГНАЛ\n\n{pair_name}\n{signal}\n\nТы решаешь: входить или нет"
            bot.send_message(ALLOWED_USER_ID, message)
            time.sleep(60)

def daily_report():
    now = datetime.now(pytz.timezone('Europe/Chisinau'))
    bot.send_message(ALLOWED_USER_ID, f"{now.strftime('%H:%M EET')} | ОТЧЁТ\nСигналы отправлены. Завтра с 8:00 новые.")

scheduler.add_job(send_auto_signal, 'cron', minute='0,30', hour='8-22')
scheduler.add_job(daily_report, 'cron', hour=23, minute=0)
scheduler.start()

@bot.message_handler(commands=['start'])
def start(message):
    if is_allowed(message.from_user.id):
        bot.reply_to(message, "🚀 Бот запущен! Авто-сигналы с 8:00 до 23:00 EET.\nИИ: Grok (xAI). Первый сигнал — завтра в 8:00.")
    else:
        bot.reply_to(message, "❌ Доступ запрещён.")

print("Бот запущен...")
bot.infinity_polling()