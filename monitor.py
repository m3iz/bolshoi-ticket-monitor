import asyncio
import re
from playwright.async_api import async_playwright

URL = "https://bolshoi.ru/performances/ballet/nutcracker#anchor-5"

NO_TICKETS = [
    "билетов нет",
    "нет билетов",
    "билеты отсутствуют",
]
BUY_WORDS = [
    "купить билет",
    "купить",
    "выбрать места",
    "выбрать билет",
    "в корзину",
]

def normalize(text: str) -> str:
    return re.sub(r"\\s+", " ", text.lower()).strip()

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(
            locale="ru-RU",
            timezone_id="Europe/Moscow",
            user_agent=(
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            ),
        )

        print(f"Открываю: {URL}")
        response = await page.goto(URL, wait_until="domcontentloaded", timeout=60000)
        print(f"HTTP status: {response.status if response else 'нет ответа'}")
        await page.wait_for_timeout(8000)

        title = await page.title()
        body = await page.locator("body").inner_text(timeout=20000)
        text = normalize(body)

        print(f"Заголовок: {title}")
        print(f"Размер видимого текста: {len(body)} символов")

        blocked_words = ["captcha", "проверка безопасности", "доступ ограничен", "access denied"]
        if any(word in text for word in blocked_words):
            status = "BLOCKED_OR_CHALLENGE"
        elif any(word in text for word in NO_TICKETS):
            status = "NO_TICKETS"
        elif any(word in text for word in BUY_WORDS):
            status = "POSSIBLE_TICKETS"
        else:
            status = "UNKNOWN"

        print(f"Статус проверки: {status}")
        print("--- Строки страницы, связанные с билетами и датами ---")
        relevant = [
            line.strip() for line in body.splitlines()
            if re.search(r"билет|январ|янв|купить|места|2027", line, re.I)
        ]
        for line in relevant[:80]:
            print(line[:300])

        if status == "UNKNOWN":
            print("--- Начало текста страницы для диагностики ---")
            print(body[:3500])

        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
