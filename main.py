import requests
import os
import asyncio
from datetime import datetime
from apscheduler.schedulers.asyncio import AsyncIOScheduler
import asyncio
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes


TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
WEATHER_API_KEY = os.getenv("WEATHER_API_KEY")
CHAT_ID = os.getenv("CHAT_ID")

user_city = {}


def get_weather(city):
    url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={WEATHER_API_KEY}&units=metric"
    data = requests.get(url).json()

    if "main" not in data:
        return "❌ Город не найден"

    temp = data["main"]["temp"]
    wind = data["wind"]["speed"]
    description = data["weather"][0]["description"]

    now = datetime.now()
    day = now.strftime("%A")
    time = now.strftime("%H:%M")

    advice = get_clothing_advice(temp, description)

    return f"""
🌍 {city} ({day}, {time})

🌡 Температура: {temp}
💨 Ветер: {wind}
☁️ Описание: {description}

{advice}
"""


def get_clothing_advice(temp, description):
    description = description.lower()

    if "rain" in description or (temp < 15 and "cloud" in description):
        return "🌧 Возьми зонт"

    if temp < 0:
        return "❄️ Очень холодно"
    elif temp < 10:
        return "🧥 Холодно"
    elif temp < 18:
        return "🧢 Прохладно"
    elif temp < 25:
        return "👌 Комфортно"
    else:
        return "🔥 Жарко"


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Напиши город (например: Almaty)")


async def handle_city(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    city = update.message.text

    user_city[user_id] = city

    weather = get_weather(city)
    await update.message.reply_text(weather)



async def send_weather(app):
    for user_id, city in user_city.items():
        try:
            weather = get_weather(city)
            await app.bot.send_message(chat_id=user_id, text=weather)
        except Exception as e:
            print("Error:", e)


def main():

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_city))

    scheduler = AsyncIOScheduler()

    scheduler.configure(event_loop=loop)
    scheduler.add_job(lambda: asyncio.create_task(send_weather(app)), "interval", minutes=30)
    scheduler.start()

    print("Bot started...")

    loop.run_until_complete(app.run_polling())

if __name__ == "__main__":
    main()
