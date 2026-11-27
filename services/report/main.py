"""Сервис отчётов ветклиники.

Порт 8003. Своей базы нет: спрашивает данные у клиентов (8001) и клиники (8002).
Здесь же отдаётся веб-страница.
"""

from datetime import date, timedelta
from pathlib import Path

import requests
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

CLIENTS = "http://127.0.0.1:8001"
CLINIC = "http://127.0.0.1:8002"

app = FastAPI(title="Report", description="Отчёты: выручка, загрузка врачей, прививки")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def call(url: str, params: dict | None = None):
    """Запрос к другому сервису с понятной ошибкой, если он выключен."""
    try:
        response = requests.get(url, params=params, timeout=5)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Сервис недоступен: {url} ({exc})",
        )


def check_period(date_from: date, date_to: date) -> None:
    if date_to < date_from:
        raise HTTPException(status_code=400, detail="date_to раньше date_from")


@app.get("/", include_in_schema=False)
def ui():
    """Веб-страница: клиенты, приёмы, отчёты."""
    return FileResponse(Path(__file__).with_name("ui.html"))


@app.get("/health")
def health():
    return {"service": "report", "status": "ok"}


@app.get("/report/revenue")
def revenue(date_from: date, date_to: date):
    """Выручка за период по завершённым приёмам."""
    check_period(date_from, date_to)

    appointments = call(
        f"{CLINIC}/appointments",
        {"date_from": date_from.isoformat(), "date_to": date_to.isoformat()},
    )
    done = [a for a in appointments if a["status"] == "done"]

    total = sum(a["price"] for a in done)

    by_doctor: dict[str, dict] = {}
    by_service: dict[str, dict] = {}
    for appointment in done:
        doctor = by_doctor.setdefault(
            appointment["doctor_name"],
            {"doctor": appointment["doctor_name"], "count": 0, "revenue": 0.0},
        )
        doctor["count"] += 1
        doctor["revenue"] += appointment["price"]

        service = by_service.setdefault(
            appointment["service_name"],
            {"service": appointment["service_name"], "count": 0, "revenue": 0.0},
        )
        service["count"] += 1
        service["revenue"] += appointment["price"]

    by_day: dict[str, float] = {}
    for appointment in done:
        day = appointment["starts_at"][:10]
        by_day[day] = by_day.get(day, 0.0) + appointment["price"]

    return {
        "date_from": date_from.isoformat(),
        "date_to": date_to.isoformat(),
        "appointments": len(done),
        "total": round(total, 2),
        "by_day": [
            {"date": day, "revenue": round(value, 2)}
            for day, value in sorted(by_day.items())
        ],
        "by_doctor": sorted(
            (
                {**row, "revenue": round(row["revenue"], 2)}
                for row in by_doctor.values()
            ),
            key=lambda row: -row["revenue"],
        ),
        "by_service": sorted(
            (
                {**row, "revenue": round(row["revenue"], 2)}
                for row in by_service.values()
            ),
            key=lambda row: -row["revenue"],
        ),
    }


@app.get("/report/doctors")
def doctors(date_from: date, date_to: date):
    """Загрузка врачей: сколько приёмов и сколько заработали."""
    check_period(date_from, date_to)

    appointments = call(
        f"{CLINIC}/appointments",
        {"date_from": date_from.isoformat(), "date_to": date_to.isoformat()},
    )
    all_doctors = call(f"{CLINIC}/doctors")

    stats = {
        d["id"]: {
            "doctor_id": d["id"],
            "doctor": d["full_name"],
            "specialization": d["specialization"],
            "appointments": 0,
            "done": 0,
            "revenue": 0.0,
        }
        for d in all_doctors
    }

    for appointment in appointments:
        row = stats.get(appointment["doctor_id"])
        if row is None or appointment["status"] == "cancelled":
            continue
        row["appointments"] += 1
        if appointment["status"] == "done":
            row["done"] += 1
            row["revenue"] += appointment["price"]

    result = sorted(stats.values(), key=lambda row: -row["appointments"])
    for row in result:
        row["revenue"] = round(row["revenue"], 2)
    return result


@app.get("/report/vaccinations")
def vaccinations(days: int = 30):
    """Кому скоро делать прививку."""
    today = date.today()
    until = today + timedelta(days=days)

    rows = call(
        f"{CLINIC}/vaccinations",
        {"from_date": today.isoformat(), "to_date": until.isoformat()},
    )
    pets = {p["id"]: p for p in call(f"{CLIENTS}/pets")}

    result = []
    for row in rows:
        pet = pets.get(row["pet_id"])
        if pet is None:
            continue
        result.append(
            {
                "pet_id": row["pet_id"],
                "pet": pet["name"],
                "owner": pet["owner_name"],
                "vaccine": row["vaccine"],
                "next_date": row["next_date"],
                "days_left": (date.fromisoformat(row["next_date"]) - today).days,
            }
        )

    result.sort(key=lambda row: row["days_left"])
    return result


@app.get("/report/dashboard")
def dashboard():
    """Всё, что нужно для главной страницы, одним запросом."""
    owners = call(f"{CLIENTS}/owners")
    pets = call(f"{CLIENTS}/pets")
    doctors = call(f"{CLINIC}/doctors")
    services = call(f"{CLINIC}/services")
    appointments = call(f"{CLINIC}/appointments")

    today = date.today()
    month_start = today.replace(day=1)

    revenue_month = 0.0
    for appointment in appointments:
        if appointment["status"] != "done":
            continue
        if date.fromisoformat(appointment["starts_at"][:10]) < month_start:
            continue
        revenue_month += appointment["price"]

    planned = [a for a in appointments if a["status"] == "planned"]
    pets_by_id = {p["id"]: p for p in pets}

    upcoming = sorted(planned, key=lambda a: a["starts_at"])[:5]
    for appointment in upcoming:
        pet = pets_by_id.get(appointment["pet_id"])
        appointment["pet_name"] = pet["name"] if pet else "?"

    return {
        "owners": len(owners),
        "pets": len(pets),
        "doctors": len(doctors),
        "services": len(services),
        "appointments_today": sum(
            1 for a in appointments if a["starts_at"][:10] == today.isoformat()
        ),
        "planned": len(planned),
        "revenue_month": round(revenue_month, 2),
        "vaccinations_soon": len(vaccinations(30)),
        "upcoming": upcoming,
    }


@app.get("/report/pet/{pet_id}")
def pet_card(pet_id: int):
    """Карточка питомца: данные, все приёмы и все прививки."""
    pets = call(f"{CLIENTS}/pets")
    pet = next((p for p in pets if p["id"] == pet_id), None)
    if pet is None:
        raise HTTPException(status_code=404, detail="Питомец не найден")

    return {
        "pet": pet,
        "appointments": call(f"{CLINIC}/appointments", {"pet_id": pet_id}),
        "vaccinations": call(f"{CLINIC}/vaccinations", {"pet_id": pet_id}),
    }
