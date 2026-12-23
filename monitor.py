import asyncio
import re
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError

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
    return re.sub(r"\s+", " ", text.lower()).strip()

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

        # Images, fonts and video are not needed for ticket-status detection.
        async def filter_heavy_resources(route):
            if route.request.resource_type in ("image", "font", "media"):
                await route.abort()
            else:
                await route.continue_()

        await page.route("**/*", filter_heavy_resources)

        print(f"Открываю: {URL}", flush=True)
        response = None
        try:
            # 'commit' waits only for the response headers, not for every
            # script, image or analytics request to finish loading.
            response = await page.goto(URL, wait_until="commit", timeout=60000)
        except PlaywrightTimeoutError:
            print("Не удалось получить ответ от сайта за 60 секунд.", flush=True)
            await browser.close()
            raise

        print(f"HTTP status: {response.status if response else 'нет ответа'}", flush=True)

        try:
            await page.wait_for_load_state("domcontentloaded", timeout=20000)
        except PlaywrightTimeoutError:
            print("DOM не сообщил о полной загрузке; пробую прочитать уже загруженную страницу.", flush=True)

        try:
            await page.locator("body").wait_for(state="attached", timeout=15000)
            await page.wait_for_timeout(5000)
            title = await page.title()
            body = await page.locator("body").inner_text(timeout=20000)
        except PlaywrightTimeoutError:
            print("Страница ответила, но её текст не удалось получить.", flush=True)
            await browser.close()
            raise

        text = normalize(body)
        print(f"Заголовок: {title}", flush=True)
        print(f"Размер видимого текста: {len(body)} символов", flush=True)

        blocked_words = ["captcha", "проверка безопасности", "доступ ограничен", "access denied"]
        if response and response.status >= 400:
            status = "HTTP_ERROR"
        elif any(word in text for word in blocked_words):
            status = "BLOCKED_OR_CHALLENGE"
        elif any(word in text for word in NO_TICKETS):
            status = "NO_TICKETS"
        elif any(word in text for word in BUY_WORDS):
            status = "POSSIBLE_TICKETS"
        else:
            status = "UNKNOWN"

        print(f"Статус проверки: {status}", flush=True)
        print("--- Строки страницы, связанные с билетами и датами ---", flush=True)
        relevant = [
            line.strip() for line in body.splitlines()
            if re.search(r"билет|январ|янв|купить|места|2027", line, re.I)
        ]
        for line in relevant[:80]:
            print(line[:300], flush=True)

        if status == "UNKNOWN":
            print("--- Начало текста страницы для диагностики ---", flush=True)
            print(body[:3500], flush=True)

        await browser.close()

        # Unknown/block/error must not be interpreted as "no tickets".
        if status in ("UNKNOWN", "BLOCKED_OR_CHALLENGE", "HTTP_ERROR"):
            raise RuntimeError(f"Не удалось надёжно определить статус: {status}")

if __name__ == "__main__":
    asyncio.run(main())
