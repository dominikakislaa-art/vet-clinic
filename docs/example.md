# Пример работы


## 0. Запуск

```powershell
cd "D:\Проект по умолчанию"
.\start.ps1
```

Откроются три окна. Не закрывайте их, пока работаете.

Самый простой способ всё проверить — открыть **сайт**: <http://127.0.0.1:8003/>
Там три вкладки: «Клиенты», «Приёмы», «Отчёты».

Дальше описан тот же сценарий через API — так видно, что происходит «под капотом».

Проверка, что всё живо:

- <http://127.0.0.1:8001/health>
- <http://127.0.0.1:8002/health>
- <http://127.0.0.1:8003/health>

---

## 1. Владелец

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8001/owners `
  -ContentType "application/json" `
  -Body '{"full_name":"Иванов Иван Иванович","phone":"+375 29 123-45-67"}'
```

Ответ:

```json
{ "id": 1, "full_name": "Иванов Иван Иванович", "phone": "+375 29 123-45-67" }
```

---

## 2. Питомец

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8001/pets `
  -ContentType "application/json" `
  -Body '{"name":"Барсик","species":"кошка","breed":"Британская","owner_id":1}'
```

Ответ:

```json
{ "id": 1, "name": "Барсик", "species": "кошка", "breed": "Британская", "owner_id": 1, "owner_name": "Иванов Иван Иванович" }
```

---

## 3. Врач

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8002/doctors `
  -ContentType "application/json" `
  -Body '{"full_name":"Петрова Анна Сергеевна","specialization":"терапевт"}'
```

---

## 4. Услуги

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8002/services `
  -ContentType "application/json" `
  -Body '{"name":"Консультация","price":25}'
```

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8002/services `
  -ContentType "application/json" `
  -Body '{"name":"Вакцинация","price":40}'
```

---

## 5. Запись на приём

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8002/appointments `
  -ContentType "application/json" `
  -Body '{"pet_id":1,"doctor_id":1,"service_id":1,"starts_at":"2026-11-28T10:00:00"}'
```

Ответ:

```json
{
  "id": 1,
  "pet_id": 1,
  "doctor_id": 1,
  "service_id": 1,
  "starts_at": "2026-11-28T10:00:00",
  "status": "planned",
  "diagnosis": "",
  "price": 25.0,
  "doctor_name": "Петрова Анна Сергеевна",
  "service_name": "Консультация"
}
```

Если попробовать записать **второго** питомца к этому же врачу на это же время:

```json
400 { "detail": "У этого врача уже есть приём на это время" }
```

---

## 6. Второй приём — вакцинация

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8002/appointments `
  -ContentType "application/json" `
  -Body '{"pet_id":1,"doctor_id":1,"service_id":2,"starts_at":"2026-11-28T11:00:00"}'
```

---

## 7. Завершение приёма

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8002/appointments/1/complete `
  -ContentType "application/json" `
  -Body '{"diagnosis":"Здоров, рекомендован осмотр через год"}'
```

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8002/appointments/2/complete `
  -ContentType "application/json" `
  -Body '{"diagnosis":"Прививка сделана, реакций нет"}'
```

Пустой диагноз сервис не примет:

```json
400 { "detail": "Нужно указать диагноз" }
```

---

## 8. Вакцинация

Дата следующей прививки через 14 дней (в реальности — через год).

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8002/vaccinations `
  -ContentType "application/json" `
  -Body '{"pet_id":1,"vaccine":"Бешенство","date":"2026-11-27","next_date":"2026-12-11"}'
```

Если `next_date` не указать, сервис сам прибавит 365 дней.

---

## 9. Выручка за ноябрь

```powershell
Invoke-RestMethod "http://127.0.0.1:8003/report/revenue?date_from=2026-11-01&date_to=2026-11-30"
```

Ответ:

```json
{
  "date_from": "2026-11-01",
  "date_to": "2026-11-30",
  "appointments": 2,
  "total": 65.0,
  "by_day": [
    { "date": "2026-11-28", "revenue": 65.0 }
  ],
  "by_doctor": [
    { "doctor": "Петрова Анна Сергеевна", "count": 2, "revenue": 65.0 }
  ],
  "by_service": [
    { "service": "Вакцинация", "count": 1, "revenue": 40.0 },
    { "service": "Консультация", "count": 1, "revenue": 25.0 }
  ]
}
```

Как это получилось:

| Шаг | Расчёт |
|---|---|
| Консультация | 1 приём × 25 Br = **25 Br** |
| Вакцинация | 1 приём × 40 Br = **40 Br** |
| Итого | 25 + 40 = **65 Br** |

---

## 10. Загрузка врачей

```powershell
Invoke-RestMethod "http://127.0.0.1:8003/report/doctors?date_from=2026-11-01&date_to=2026-11-30"
```

Ответ:

```json
[
  {
    "doctor_id": 1,
    "doctor": "Петрова Анна Сергеевна",
    "specialization": "терапевт",
    "appointments": 2,
    "done": 2,
    "revenue": 65.0
  }
]
```

---

## 11. Кому скоро прививка

```powershell
Invoke-RestMethod "http://127.0.0.1:8003/report/vaccinations?days=30"
```

Ответ:

```json
[
  {
    "pet_id": 1,
    "pet": "Барсик",
    "owner": "Иванов Иван Иванович",
    "vaccine": "Бешенство",
    "next_date": "2026-12-11",
    "days_left": 14
  }
]
```

---

## 12. Поиск питомца

```powershell
Invoke-RestMethod "http://127.0.0.1:8001/pets?q=Барс"
```

Ищет по кличке питомца и по ФИО владельца.

---

## 13. Дашборд и карточка питомца

```powershell
Invoke-RestMethod "http://127.0.0.1:8003/report/dashboard"
Invoke-RestMethod "http://127.0.0.1:8003/report/pet/1"
```

`/report/dashboard` отдаёт всё для главной страницы одним запросом:
количество владельцев, питомцев, врачей, приёмов сегодня, запланированных,
выручку за месяц, ближайшие прививки и ближайшие приёмы.

`/report/pet/1` — карточка питомца: данные, все приёмы и все прививки.

---

## 14. Перенос приёма

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8002/appointments/1/reschedule `
  -ContentType "application/json" `
  -Body '{"starts_at":"2026-11-29T15:00:00"}'
```

Перенести можно только запланированный приём. Если у врача уже есть приём
на это время, вернётся `400`.

---

## 15. Расписание врача на день

```powershell
Invoke-RestMethod "http://127.0.0.1:8002/appointments?doctor_id=1&date_from=2026-11-27&date_to=2026-11-27"
```

Ответ — все приёмы выбранного врача за день. В интерфейсе это вкладка
«Расписание»: выбрать врача и дату, посмотреть записи и действия.

---

## 16. Запись на приём через интерфейс

Откройте <http://127.0.0.1:8003/#booking> — раздел «Запись на приём».
Администратор выбирает существующего владельца и питомца или добавляет новых.
Интерфейс сам вызывает:

1. `POST /owners` — если клиент новый;
2. `POST /pets` — если питомец новый;
3. `POST /appointments` — создаёт запись.

Занятые часы врача на выбранную дату показываются прямо в форме. Если время
уже занято, сервис вернёт `400`, и запись не создастся.

---

## Как сбросить данные

Остановите сервисы (закройте окна) и удалите файлы баз:

```powershell
Remove-Item "D:\Проект по умолчанию\services\clients\clients.db"
Remove-Item "D:\Проект по умолчанию\services\clinic\clinic.db"
```

При следующем запуске базы создадутся пустыми.

---

## Автоматический прогон

Если не хочется вводить команды по одной:

```powershell
python demo.py
```

Скрипт сам создаст владельца, питомца, врача, услуги, два приёма и вакцинацию,
а потом покажет выручку, загрузку врачей и ближайшие прививки.

Чтобы сразу получить красивую демо-базу (4 врача, 3 владельца, 6 питомцев,
21 приём и 4 прививки), запустите:

```powershell
python seed.py
```

Скрипт работает только на пустых базах и не создаёт дубликаты.
