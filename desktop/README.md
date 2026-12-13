# Нативный desktop-клиент

Desktop-клиент на PyQt6 обращается к REST API FastAPI по HTTP/JSON. Он использует тот же backend и PostgreSQL, что веб-интерфейс, и не подключается к базе данных напрямую.

Сначала из корня проекта создайте окружение, установите зависимости и запустите PostgreSQL:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
docker compose up -d --wait db
```

В первом терминале запустите API и веб-приложение:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

Во втором терминале откройте desktop-клиент:

```powershell
.\.venv\Scripts\python.exe desktop\main.py
```

Desktop требует работающий FastAPI. Адрес задаётся в корневом `.env` через `WEB_URL`, например `WEB_URL=http://127.0.0.1:8000`. Если параметр отсутствует, клиент использует локальный адрес и порт из `APP_PORT` (по умолчанию 8000).
