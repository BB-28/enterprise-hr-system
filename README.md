# Personnel Registry — актуальная ветка develop

Система кадрового учёта предприятия. Проект содержит FastAPI REST API, веб-интерфейс, PyQt6 desktop-клиент и PostgreSQL 16. REST API доступен под `/api/v1`, Swagger — `/docs`.

## Основные возможности

- справочники сотрудников, подразделений и помещений;
- REST CRUD API;
- начало и завершение рабочего дня, история интервалов;
- API-отчёт сотрудников с фильтрами по подчинённым, подразделениям, доступам в помещения и часам за предыдущий календарный месяц;
- Docker Compose для PostgreSQL.
- Структура проекта и проверки описаны в `docs/architecture.md` и `tests/`.

Веб-интерфейс и нативное PyQt desktop-приложение являются двумя клиентами одного FastAPI backend и PostgreSQL. Desktop использует REST API и не имеет прямого доступа к базе.

## Windows: запуск

Нужны Python 3.11+ и запущенный Docker Desktop. В PowerShell из корня проекта подготовьте окружение и базу данных:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
docker compose up -d --wait db
```

Запустите FastAPI и веб-интерфейс в первом терминале:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

Сайт: http://127.0.0.1:8000. API и Swagger: http://127.0.0.1:8000/docs. Для нативного PyQt6-клиента откройте второй терминал и выполните:

```powershell
.\.venv\Scripts\python.exe desktop\main.py
```

Адрес API настраивается через `WEB_URL` в `.env`; по умолчанию используется `http://127.0.0.1:8000`. Подробности: [desktop/README.md](desktop/README.md).

## Linux/Kali

Создайте виртуальное окружение, установите `requirements.txt`, подготовьте `.env` из `.env.example`, запустите PostgreSQL через `docker compose up -d db`, затем используйте команды:

```bash
.venv/bin/python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
.venv/bin/python desktop/main.py
```

## Рабочее время и база

Модель `attendance_record` хранит интервалы с временными метками и часовым поясом. API операции начала/окончания и чтения истории находятся в `backend/api.py`. Месячный фильтр отчёта учитывает предыдущий календарный месяц в часовом поясе Europe/Moscow; часы в интервалах на границе месяца относятся к фактической части интервала внутри этого месяца.

`database/schema.sql` — схема только для создания пустой базы и полного сброса. Она содержит DROP TABLE и удаляет данные. Не запускайте `database/init_db.py` на базе с нужными данными. Для существующей БД применяйте миграции из `database/migrations/`. Миграция открытых смен прервётся при дублирующихся незакрытых записях: сначала разберите такие данные вручную.

```powershell
docker compose exec db psql -U enterprise_hr_system -d enterprise_hr_system
```

`.env` содержит локальные настройки и не должен попадать в Git. Пример конфигурации хранится в `.env.example`.
