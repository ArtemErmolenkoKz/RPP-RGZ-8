import json
import time
from urllib.error import URLError
from urllib.request import Request, urlopen

base = "http://127.0.0.1:8000"


def post(path, role, body, expected):
    request = Request(base + path, data=json.dumps(body).encode(), headers={
        "Content-Type": "application/json", "X-Role": role, "X-Actor": "smoke",
    })
    with urlopen(request, timeout=5) as response:
        item = json.load(response)
        print("POST", path, response.status, item["status"])
        if item["status"] != expected:
            raise RuntimeError("Неожиданное состояние заявки")
        return item


if __name__ == "__main__":
    for attempt in range(40):
        try:
            with urlopen(base + "/health", timeout=4) as response:
                if response.status == 200:
                    print("GET /health", response.status, json.load(response))
                    break
        except (URLError, ConnectionError, TimeoutError):
            time.sleep(2)
    else:
        raise RuntimeError("Сервис не готов")

    path = "/api/v1/account-applications"
    item = post(path, "client", {
        "company": "ООО Пример", "inn": "1234567890", "address": "Новосибирск",
        "director": "Иванов", "currency": "RUB", "documents_complete": True,
    }, "submitted")
    post(path + "/" + item["id"] + "/actions/start", "manager", {}, "checking")
