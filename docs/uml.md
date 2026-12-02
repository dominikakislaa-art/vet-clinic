# UML-диаграммы — «Лапа Друга»

Диаграммы нарисованы в Mermaid: GitHub показывает их как картинки прямо в файле.

---

## 1. Диаграмма вариантов использования (use case)

```mermaid
flowchart LR
    Admin["Администратор"]
    Vet["Врач"]
    Client["Клиент"]
    Dir["Директор"]

    subgraph S["Система «Лапа Друга»"]
        U1["Вести владельцев и питомцев"]
        U2["Вести врачей и услуги"]
        U15["Добавить врача"]
        U3["Записать на приём"]
        U4["Завершить приём (диагноз)"]
        U5["Отменить приём"]
        U6["Сохранить вакцинацию"]
        U7["Отчёт о выручке"]
        U8["Отчёт о загрузке врачей"]
        U9["Напоминание о прививке"]
        U10["Перенести приём"]
        U11["Найти питомца"]
        U12["Открыть карточку питомца"]
        U13["Смотреть дашборд"]
        U14["Смотреть расписание на день"]
        U16["Записаться на приём онлайн"]
    end

    Admin --> U1
    Admin --> U2
    Admin --> U15
    Admin --> U3
    Admin --> U5
    Admin --> U10
    Admin --> U11
    Admin --> U12

    Vet --> U4
    Vet --> U6
    Vet --> U12
    Vet --> U14

    Client --> U16

    Dir --> U7
    Dir --> U8
    Dir --> U9
    Dir --> U13

    U4 -.->|"включает"| U6
    U10 -.->|"проверяет"| U3
    U16 -.->|"создаёт"| U3
```

---

## 2. Диаграмма классов

```mermaid
classDiagram
    class Owner {
        +int id
        +string full_name
        +string phone
    }

    class Pet {
        +int id
        +string name
        +string species
        +string breed
        +int owner_id
    }

    class Doctor {
        +int id
        +string full_name
        +string specialization
    }

    class Service {
        +int id
        +string name
        +float price
    }

    class Appointment {
        +int id
        +int pet_id
        +int doctor_id
        +int service_id
        +datetime starts_at
        +string status
        +string diagnosis
        +float price
    }

    class Vaccination {
        +int id
        +int pet_id
        +string vaccine
        +date date
        +date next_date
    }

    Owner "1" --> "*" Pet : владеет
    Doctor "1" --> "*" Appointment : ведёт
    Service "1" --> "*" Appointment : по услуге
    Pet "1" --> "*" Appointment : на приём
    Pet "1" --> "*" Vaccination : прививки
```

> `pet_id` в сервисе клиники — просто число, без внешнего ключа.
> Питомцы живут в другой базе, поэтому связь «мягкая» (по идентификатору).

Статусы приёма: `planned` → `done` или `cancelled`.

---

## 3. Диаграмма компонентов

```mermaid
flowchart TB
    User["Пользователь / Swagger"]

    subgraph Clients["Clients :8001"]
        CAPI["FastAPI"]
        CDB[("clients.db")]
    end

    subgraph Clinic["Clinic :8002"]
        KAPI["FastAPI"]
        KDB[("clinic.db")]
    end

    subgraph Report["Report :8003"]
        UI["Веб-страница /"]
        RAPI["FastAPI"]
    end

    User --> UI
    User --> CAPI
    User --> KAPI
    User --> RAPI

    CAPI --> CDB
    KAPI --> KDB

    UI -->|"fetch"| CAPI
    UI -->|"fetch"| KAPI
    UI -->|"fetch"| RAPI

    RAPI -->|"GET /pets"| CAPI
    RAPI -->|"GET /appointments, /doctors, /vaccinations"| KAPI
```

---

## 4. Диаграмма последовательности — запись, приём, отчёт

```mermaid
sequenceDiagram
    actor Admin as Администратор
    participant Clinic as Clinic API
    participant DB as clinic.db
    actor Vet as Врач
    actor Dir as Директор
    participant Rep as Report API

    Admin->>Clinic: POST /appointments (питомец, врач, услуга, время)
    Clinic->>DB: проверить, свободно ли время у врача
    alt время свободно
        Clinic->>DB: сохранить приём (status=planned)
        Clinic-->>Admin: 201 Created
    else время занято
        Clinic-->>Admin: 400 «У врача уже есть приём»
    end

    Vet->>Clinic: POST /appointments/{id}/complete (диагноз)
    Clinic->>Clinic: проверить, что диагноз не пустой
    Clinic->>DB: status=done
    Clinic-->>Vet: 200 OK

    Dir->>Rep: GET /report/revenue?date_from&date_to
    Rep->>Clinic: GET /appointments (за период)
    Clinic-->>Rep: список приёмов
    Rep->>Rep: сложить цены только завершённых
    Rep-->>Dir: JSON с выручкой
```

---

## 5. Диаграмма «сущность — связь» (ER)

```mermaid
erDiagram
    OWNER ||--o{ PET : "1 : много"
    DOCTOR ||--o{ APPOINTMENT : "1 : много"
    SERVICE ||--o{ APPOINTMENT : "1 : много"
    PET ||--o{ APPOINTMENT : "1 : много"
    PET ||--o{ VACCINATION : "1 : много"

    OWNER {
        int id PK
        string full_name
        string phone
    }
    PET {
        int id PK
        string name
        string species
        string breed
        int owner_id FK
    }
    DOCTOR {
        int id PK
        string full_name
        string specialization
    }
    SERVICE {
        int id PK
        string name
        float price
    }
    APPOINTMENT {
        int id PK
        int pet_id
        int doctor_id FK
        int service_id FK
        datetime starts_at
        string status
        string diagnosis
        float price
    }
    VACCINATION {
        int id PK
        int pet_id
        string vaccine
        date date
        date next_date
    }
```

---

## 6. Почему это микросервисы

| Сервис | Отвечает за | Своя база |
|---|---|---|
| Clients | кто владелец и какие у него питомцы | `clients.db` |
| Clinic | кто лечит, чем и когда | `clinic.db` |
| Report | считает итоги, ничего не хранит | нет базы |

Правила, которые делают это микросервисами:

1. **Своя база у каждого.** Clinic не читает `clients.db`, Clients не читает `clinic.db`.
2. **Общение только по HTTP.** Report не ходит в чужие базы, а спрашивает API.
3. **Можно уронить один сервис.** Если упадёт Report, клиенты и приёмы продолжат работать.
4. **Нет общих таблиц.** Связь между питомцем и приёмом — просто число `pet_id`.
