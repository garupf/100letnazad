import os
import re
import requests
from datetime import datetime, timezone, timedelta

TG_TOKEN = os.environ["TG_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]
AI_API_KEY = os.environ["AI_API_KEY"]

# 1. Вычисляем дату 100 лет назад (UTC+5)
tz = timezone(timedelta(hours=5))
now = datetime.now(tz)
target_year = now.year - 100

months_ru = [
    "", "января", "февраля", "марта", "апреля", "мая", "июня",
    "июля", "августа", "сентября", "октября", "ноября", "декабря"
]
months_en = [
    "", "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December"
]

date_str = f"{now.day} {months_ru[now.month]} {target_year} года"
headers_wiki = {"User-Agent": "History100YearsBot/1.0 (personal project)"}

# 2. Собираем реальные факты из Википедии через официальное API
def get_wiki_facts():
    facts = []
    
    # А) Русская Википедия: страница конкретного дня (например, 11_декабря)
    ru_day_title = f"{now.day}_{months_ru[now.month]}"
    ru_url = "https://" + f"ru.wikipedia.org/w/api.php?action=query&prop=extracts&explaintext=1&titles={ru_day_title}&format=json"
    try:
        r = requests.get(ru_url, headers=headers_wiki, timeout=10).json()
        pages = r["query"]["pages"]
        text = next(iter(pages.values())).get("extract", "")
        for line in text.split("\n"):
            if str(target_year) in line:
                facts.append(f"[RU Википедия - день]: {line.strip()}")
    except Exception as e:
        print("Ошибка RU день:", e)

    # Б) Английская Википедия: хроника месяца (например, December_1926)
    en_month_title = f"{months_en[now.month]}_{target_year}"
    en_url = "https://" + f"en.wikipedia.org/w/api.php?action=query&prop=extracts&explaintext=1&titles={en_month_title}&format=json"
    try:
        r = requests.get(en_url, headers=headers_wiki, timeout=10).json()
        pages = r["query"]["pages"]
        text = next(iter(pages.values())).get("extract", "")
        # Ищем упоминания конкретного числа месяца (например, "December 11, 1926")
        pattern = rf"{months_en[now.month]}\s+{now.day}\b"
        lines = text.split("\n")
        for i, line in enumerate(lines):
            if re.search(pattern, line):
                snippet = " ".join(lines[i:i+3])
                facts.append(f"[EN Википедия - хроника месяца]: {snippet[:600]}")
    except Exception as e:
        print("Ошибка EN месяц:", e)

    # В) Русская Википедия: страница всего года (например, 1926_год), раздел месяца
    ru_year_url = "https://" + f"ru.wikipedia.org/w/api.php?action=query&prop=extracts&explaintext=1&titles={target_year}_год&format=json"
    try:
        r = requests.get(ru_year_url, headers=headers_wiki, timeout=10).json()
        pages = r["query"]["pages"]
        text = next(iter(pages.values())).get("extract", "")
        for line in text.split("\n"):
            if f"{now.day} {months_ru[now.month]}" in line.lower():
                facts.append(f"[RU Википедия - год]: {line.strip()}")
    except Exception as e:
        print("Ошибка RU год:", e)

    return "\n".join(facts)

verified_facts = get_wiki_facts()

# 3. Формируем строгий промпт для нейросети
if verified_facts.strip():
    prompt = (
        f"Сегодня нужно подготовить историческую сводку за {date_str}.\n"
        f"Вот проверенные факты из энциклопедий за этот день:\n\n"
        f"{verified_facts}\n\n"
        f"ЗАДАНИЕ:\n"
        f"1. Опирайся ТОЛЬКО на приведённые выше факты. Категорически запрещено выдумывать события или приписывать этому дню события других дат.\n"
        f"2. Переведи англоязычные факты на русский язык, объедини дубли и красиво оформи списком с краткими историческими пояснениями (кто эти люди, где находится место, чем это важно).\n"
        f"3. Если среди фактов есть события в СССР — выдели их первыми.\n"
        f"4. Оформи для Telegram: используй ТОЛЬКО HTML-теги <b>жирный текст</b>, не используй звёздочки и решётки."
    )
else:
    prompt = (
        f"В энциклопедиях не нашлось точных событий именно за {date_str}. "
        f"Честно напиши первой строкой, что крупных зафиксированных событий именно в этот день не найдено, "
        f"и расскажи о 3–4 достоверных, широко известных событиях {months_ru[now.month]} {target_year} года (в СССР и мире). "
        f"Используй ТОЛЬКО HTML-теги <b>жирный текст</b>, не выдумывай даты."
    )

# 4. Запрос в ProxyAPI
ai_url = "https://" + "api.proxyapi.ru/openai/v1/chat/completions"

ai_response = requests.post(
    ai_url,
    headers={
        "Authorization": f"Bearer {AI_API_KEY}",
        "Content-Type": "application/json"
    },
    json={
        "model": "gpt-4o",  # Более точная модель, меньше склонна к выдумкам
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2  # Низкая температура = минимум фантазии, максимум строгости
    },
    timeout=40
)
if not ai_response.ok:
    print("Ошибка нейросети:", ai_response.status_code, ai_response.text)
    ai_response.raise_for_status()

text = ai_response.json()["choices"][0]["message"]["content"]

# 5. Отправка в Telegram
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

print("Достоверная сводка успешно отправлена!")

