"""Демо-данные для ветеринарной клиники.

Запускать один раз на пустых базах:
    python seed.py

Если данные уже есть — скрипт ничего не делает.
"""

from datetime import date, timedelta

import requests

CLIENTS = "http://127.0.0.1:8001"
CLINIC = "http://127.0.0.1:8002"


def get(url: str, params: dict | None = None):
    response = requests.get(url, params=params, timeout=10)
    response.raise_for_status()
    return response.json()


def post(url: str, data: dict | None = None) -> dict:
    response = requests.post(url, json=data, timeout=10)
    if response.status_code >= 400:
        raise SystemExit(f"{url} -> {response.status_code}\n{response.text}")
    return response.json()


def main() -> None:
    if get(f"{CLIENTS}/owners"):
        print("В базах уже есть данные — наполнение пропущено.")
        print("Чтобы заполнить заново, удалите clients.db и clinic.db и перезапустите сервисы.")
        return

    today = date.today()

    def day(offset: int) -> str:
        return (today + timedelta(days=offset)).isoformat()

    # --- владельцы -------------------------------------------------------
    owners = [
        {"full_name": "Иванов Иван Иванович", "phone": "+375 29 123-45-67"},
        {"full_name": "Петрова Мария Сергеевна", "phone": "+375 33 765-43-21"},
        {"full_name": "Сидоров Алексей Петрович", "phone": "+375 44 555-11-22"},
    ]
    owner_ids = [post(f"{CLIENTS}/owners", row)["id"] for row in owners]

    # --- питомцы ---------------------------------------------------------
    pets = [
        {"name": "Барсик", "species": "кошка", "breed": "Британская", "owner_id": owner_ids[0]},
        {"name": "Мурка", "species": "кошка", "breed": "Шотландская", "owner_id": owner_ids[1]},
        {"name": "Рекс", "species": "собака", "breed": "Немецкая овчарка", "owner_id": owner_ids[2]},
        {"name": "Тузик", "species": "собака", "breed": "Корги", "owner_id": owner_ids[0]},
        {"name": "Кеша", "species": "попугай", "breed": "Ара", "owner_id": owner_ids[1]},
        {"name": "Снежок", "species": "кошка", "breed": "Беспородная", "owner_id": owner_ids[2]},
    ]
    pet_ids = [post(f"{CLIENTS}/pets", row)["id"] for row in pets]

    # --- врачи -----------------------------------------------------------
    doctors = [
        {"full_name": "Петрова Анна Сергеевна", "specialization": "терапевт"},
        {"full_name": "Смирнов Олег Викторович", "specialization": "хирург"},
        {"full_name": "Кузнецова Елена Игоревна", "specialization": "стоматолог"},
        {"full_name": "Белов Дмитрий Андреевич", "specialization": "дерматолог"},
    ]
    doctor_ids = [post(f"{CLINIC}/doctors", row)["id"] for row in doctors]

    # --- услуги ----------------------------------------------------------
    services = [
        {"name": "Консультация", "price": 25},
        {"name": "Вакцинация", "price": 40},
        {"name": "Стрижка когтей", "price": 15},
        {"name": "УЗИ", "price": 60},
        {"name": "Чистка зубов", "price": 80},
        {"name": "Операция", "price": 150},
    ]
    service_ids = [post(f"{CLINIC}/services", row)["id"] for row in services]

    # --- приёмы ----------------------------------------------------------
    # (смещение дней, время, питомец, врач, услуга, статус, диагноз)
    schedule = [
        (-10, "10:00", 0, 0, 0, "done", "Здоров, плановый осмотр"),
        (-10, "12:00", 2, 1, 5, "done", "Операция прошла успешно"),
        (-8, "09:30", 3, 2, 4, "done", "Снят зубной камень"),
        (-8, "11:00", 1, 0, 0, "done", "Небольшое воспаление, назначен курс"),
        (-5, "15:00", 5, 3, 0, "done", "Кожа чистая, рекомендации даны"),
        (-3, "10:00", 4, 1, 1, "done", "Прививка сделана, реакций нет"),
        (-3, "16:00", 0, 0, 3, "done", "УЗИ без патологий"),
        (-1, "10:00", 3, 0, 0, "cancelled", ""),
        (0, "09:00", 0, 0, 0, "done", "Утренний осмотр, всё хорошо"),
        (0, "10:30", 1, 0, 1, "done", "Вакцинация, переносимость хорошая"),
        (0, "11:00", 2, 1, 5, "planned", ""),
        (0, "14:00", 3, 2, 4, "planned", ""),
        (0, "16:00", 5, 3, 0, "planned", ""),
        (1, "10:00", 1, 0, 0, "planned", ""),
        (1, "09:00", 4, 1, 1, "planned", ""),
        (1, "12:00", 0, 2, 4, "planned", ""),
        (1, "15:30", 2, 3, 0, "planned", ""),
        (2, "11:00", 5, 0, 0, "planned", ""),
        (2, "14:00", 3, 1, 3, "planned", ""),
        (3, "10:00", 0, 0, 1, "planned", ""),
        (3, "13:00", 2, 2, 4, "planned", ""),
    ]

    for offset, time, pet, doctor, service, status, diagnosis in schedule:
        appointment = post(
            f"{CLINIC}/appointments",
            {
                "pet_id": pet_ids[pet],
                "doctor_id": doctor_ids[doctor],
                "service_id": service_ids[service],
                "starts_at": f"{day(offset)}T{time}:00",
            },
        )
        if status == "done":
            post(
                f"{CLINIC}/appointments/{appointment['id']}/complete",
                {"diagnosis": diagnosis},
            )
        elif status == "cancelled":
            post(f"{CLINIC}/appointments/{appointment['id']}/cancel")

    # --- прививки --------------------------------------------------------
    vaccinations = [
        (0, "Бешенство", -3, 11),
        (1, "Комплексная", -20, 5),
        (2, "Бешенство", -40, 25),
        (4, "Орнитоз", -15, 50),
    ]
    for pet, vaccine, made, next_in in vaccinations:
        post(
            f"{CLINIC}/vaccinations",
            {
                "pet_id": pet_ids[pet],
                "vaccine": vaccine,
                "date": day(made),
                "next_date": day(next_in),
            },
        )

    print("Готово! Добавлено:")
    print(f"  владельцев: {len(owners)}")
    print(f"  питомцев:   {len(pets)}")
    print(f"  врачей:     {len(doctors)}")
    print(f"  услуг:      {len(services)}")
    print(f"  приёмов:    {len(schedule)}")
    print(f"  прививок:   {len(vaccinations)}")
    print("Откройте http://127.0.0.1:8003/")


if __name__ == "__main__":
    main()
