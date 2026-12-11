import os
import requests
from datetime import datetime, timezone, timedelta

TG_TOKEN = os.environ["TG_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]
AI_API_KEY = os.environ["AI_API_KEY"]

# Дата 100 лет назад (UTC+5)
tz = timezone(timedelta(hours=5))
now = datetime.now(tz)
target_year = now.year - 100

months = [
    "", "января", "февраля", "марта", "апреля", "мая", "июня",
    "июля", "августа", "сентября", "октября", "ноября", "декабря"
]
date_str = f"{now.day} {months[now.month]} {target_year} года"

prompt = (
    f"Расскажи, какие заметные исторические события произошли {date_str} "
    f"(или в эти дни {months[now.month]} {target_year} года). "
    f"Сделай акцент на событиях в СССР и мире, упомяни политику, технику и культуру. "
    f"Оформи списком из 4–5 пунктов с краткими пояснениями для Telegram. "
    f"Используй только HTML-теги <b>текст</b> для жирного шрифта, не используй звёздочки."
)

# Собираем полный адрес ProxyAPI (если у вас официальный OpenAI, замените на https://openai.com)
ai_url = "https://" + "api.proxyapi.ru/openai/v1/chat/completions"

ai_response = requests.post(
    ai_url,
    headers={
        "Authorization": f"Bearer {AI_API_KEY}",
        "Content-Type": "application/json"
    },
    json={
        "model": "gpt-4o-mini",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.7
    },
    timeout=30
)
if not ai_response.ok:
    print("Ошибка нейросети:", ai_response.status_code, ai_response.text)
    ai_response.raise_for_status()

text = ai_response.json()["choices"][0]["message"]["content"]

# Собираем полный адрес Telegram API
message = f"📅 <b>Этот день 100 лет назад ({date_str}):</b>\n\n{text}"
tg_url = "https://" + f"api.telegram.org/bot{TG_TOKEN}/sendMessage"

tg_response = requests.post(
    tg_url,
    json={
        "chat_id": CHAT_ID,
        "text": message,
        "parse_mode": "HTML"
    },
    timeout=15
)
if not tg_response.ok:
    print("Ошибка Telegram:", tg_response.status_code, tg_response.text)
    tg_response.raise_for_status()

print("Сообщение успешно отправлено!")
