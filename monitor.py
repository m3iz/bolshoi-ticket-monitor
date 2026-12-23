import json
import urllib.error
import urllib.request
from datetime import date

API_URL = "https://ticket.bolshoi.ru/api/v1/client/shows"
HEADERS = {
    "Accept": "application/json",
    "User-Agent": "Mozilla/5.0 (compatible; BolshoiTicketMonitor/1.0)",
}

def main():
    request = urllib.request.Request(API_URL, headers=HEADERS)

    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            status = response.status
            raw = response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as error:
        status = error.code
        raw = error.read().decode("utf-8", errors="replace")
    except Exception as error:
        raise RuntimeError(f"Не удалось подключиться к билетному API: {error}") from error

    print(f"API: {API_URL}")
    print(f"HTTP status: {status}")

    if status in (401, 403):
        print("API требует авторизацию или блокирует запрос из GitHub Actions.")
        print("Ответ сервера (первые 1000 символов):")
        print(raw[:1000])
        raise SystemExit(2)

    if status != 200:
        print("Ответ сервера (первые 1000 символов):")
        print(raw[:1000])
        raise RuntimeError(f"Билетный API вернул HTTP {status}")

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as error:
        print("Сервер вернул не JSON. Начало ответа:")
        print(raw[:1000])
        raise RuntimeError("Не удалось разобрать ответ билетного API") from error

    if isinstance(data, dict):
        data = data.get("data", data.get("shows", data))

    if not isinstance(data, list):
        print(json.dumps(data, ensure_ascii=False)[:2000])
        raise RuntimeError("Неожиданный формат списка сеансов")

    print(f"Всего сеансов в API: {len(data)}")
    found = []

    for show in data:
        if not isinstance(show, dict):
            continue
        name = str(show.get("showName", "")).strip()
        show_date = str(show.get("specDate", ""))[:10]
        start_time = str(show.get("startTime", ""))[:5]

        if "щелкунчик" not in name.lower().replace("ё", "е"):
            continue
        if not show_date.startswith("2027-01-"):
            continue

        item = {
            "showId": show.get("showId"),
            "showName": name,
            "specDate": show_date,
            "startTime": start_time,
        }
        found.append(item)
        print("Найден сеанс: " + json.dumps(item, ensure_ascii=False))

    print(f"Январских сеансов «Щелкунчик» 2027 найдено: {len(found)}")
    if not found:
        print("Это ещё не означает, что билетов нет: проверен только список сеансов, не схема мест.")

if __name__ == "__main__":
    main()
