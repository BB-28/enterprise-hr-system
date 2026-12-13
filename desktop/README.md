# Desktop-клиент

Desktop-клиент открывает веб-интерфейс в окне PyQt6 WebEngine. Сначала запустите PostgreSQL и FastAPI из корня проекта:

```powershell
docker compose up -d db
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

В другом терминале запустите desktop:

```powershell
.\.venv\Scripts\python.exe desktop\main.py
```

Адрес берётся из `WEB_URL` в корневом `.env`. По умолчанию используется `http://127.0.0.1:8000`; для сервера на другой машине задайте, например, `WEB_URL=http://192.168.1.120:8000`. При недоступном адресе приложение покажет подсказку.
