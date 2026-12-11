import os
import requests
from datetime import datetime, timezone, timedelta

# 1. Получаем секретные ключи из настроек GitHub
TG_TOKEN = os.environ["TG_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]
AI_API_KEY = os.environ["AI_API_KEY"]

# 2. Вычисляем текущую дату (UTC+5) и дату 100 лет назад
tz = timezone(timedelta(hours=5))
now = datetime.now(tz)
target_year = now.year - 100

months = [
    "", "января", "февраля", "марта", "апреля", "мая", "июня",
    "июля", "августа", "сентября", "октября", "ноября", "декабря"
]
date_str = f"{now.day} {months[now.month]} {target_year} года"

# 3. Формируем задание для нейросети
prompt = (
    f"Расскажи, какие заметные исторические события произошли {date_str} "
    f"(или в эти дни {months[now.month]} {target_year} года). "
    f"Сделай акцент на событиях в СССР и мире, упомяни политику, технику и культуру. "
    f"Оформи списком из 4–5 пунктов с краткими пояснениями для Telegram. "
    f"Используй только HTML-теги <b>текст</b> для жирного шрифта, не используй звёздочки."
)

# 4. Отправляем запрос в нейросеть (через ProxyAPI)
# Если используете официальный OpenAI, замените адрес на https://openai.com
ai_url = "https://proxyapi.ru"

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
ai_response.raise_for_status()
text = ai_response.json()["choices"][0]["message"]["content"]

# 5. Отправляем готовое сообщение в ваш Telegram
message = f"📅 <b>Этот день 100 лет назад ({date_str}):</b>\n\n{text}"
tg_url = f"https://telegram.org{TG_TOKEN}/sendMessage"

tg_response = requests.post(
    tg_url,
    json={
        "chat_id": CHAT_ID,
        "text": message,
        "parse_mode": "HTML"
    },
    timeout=15
)
tg_response.raise_for_status()
print("Сообщение успешно отправлено!")
