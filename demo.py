"""Демонстрация работы ветклиники.

Перед запуском поднимите три сервиса (start.ps1) и убедитесь, что базы пустые.
Если запускаете второй раз — удалите services/clients/clients.db и
services/clinic/clinic.db, иначе данные задвоятся.
"""

from datetime import date, timedelta

import requests

CLIENTS = "http://127.0.0.1:8001"
CLINIC = "http://127.0.0.1:8002"
REPORT = "http://127.0.0.1:8003"


def post(url: str, data: dict | None = None) -> dict:
    response = requests.post(url, json=data, timeout=10)
    print(f"POST {url} -> {response.status_code}")
    print(f"     {response.text}")
    response.raise_for_status()
    return response.json()


def get(url: str, params: dict | None = None) -> list | dict:
    response = requests.get(url, params=params, timeout=10)
    print(f"GET  {url} -> {response.status_code}")
    print(f"     {response.text}")
    response.raise_for_status()
    return response.json()


def main() -> None:
    today = date.today()
    tomorrow = today + timedelta(days=1)
    month_start = today.replace(day=1)
    month_end = (month_start + timedelta(days=32)).replace(day=1) - timedelta(days=1)

    print("=== 1. Владелец ===")
    owner = post(
        f"{CLIENTS}/owners",
        {"full_name": "Иванов Иван Иванович", "phone": "+375 29 123-45-67"},
    )

    print("\n=== 2. Питомец ===")
    pet = post(
        f"{CLIENTS}/pets",
        {
            "name": "Барсик",
            "species": "кошка",
            "breed": "Британская",
            "owner_id": owner["id"],
        },
    )

    print("\n=== 3. Врач ===")
    doctor = post(
        f"{CLINIC}/doctors",
        {"full_name": "Петрова Анна Сергеевна", "specialization": "терапевт"},
    )

    print("\n=== 4. Услуги ===")
    consultation = post(
        f"{CLINIC}/services",
        {"name": "Консультация", "price": 25},
    )
    vaccination_service = post(
        f"{CLINIC}/services",
        {"name": "Вакцинация", "price": 40},
    )

    print("\n=== 5. Запись на консультацию ===")
    first = post(
        f"{CLINIC}/appointments",
        {
            "pet_id": pet["id"],
            "doctor_id": doctor["id"],
            "service_id": consultation["id"],
            "starts_at": f"{tomorrow.isoformat()}T10:00:00",
        },
    )

    print("\n=== 6. Запись на вакцинацию ===")
    second = post(
        f"{CLINIC}/appointments",
        {
            "pet_id": pet["id"],
            "doctor_id": doctor["id"],
            "service_id": vaccination_service["id"],
            "starts_at": f"{tomorrow.isoformat()}T11:00:00",
        },
    )

    print("\n=== 7. Завершение приёмов ===")
    post(
        f"{CLINIC}/appointments/{first['id']}/complete",
        {"diagnosis": "Здоров, рекомендован осмотр через год"},
    )
    post(
        f"{CLINIC}/appointments/{second['id']}/complete",
        {"diagnosis": "Прививка сделана, реакций нет"},
    )

    print("\n=== 8. Вакцинация (следующая через 14 дней) ===")
    post(
        f"{CLINIC}/vaccinations",
        {
            "pet_id": pet["id"],
            "vaccine": "Бешенство",
            "date": today.isoformat(),
            "next_date": (today + timedelta(days=14)).isoformat(),
        },
    )

    print("\n=== 9. Выручка за месяц ===")
    get(
        f"{REPORT}/report/revenue",
        {"date_from": month_start.isoformat(), "date_to": month_end.isoformat()},
    )

    print("\n=== 10. Загрузка врачей ===")
    get(
        f"{REPORT}/report/doctors",
        {"date_from": month_start.isoformat(), "date_to": month_end.isoformat()},
    )

    print("\n=== 11. Скоро прививка (30 дней) ===")
    get(f"{REPORT}/report/vaccinations", {"days": 30})


if __name__ == "__main__":
    main()
