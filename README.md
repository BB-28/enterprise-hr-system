# Изначальная версия

Ветка предназначена для хранения изначальной сгенерированной ИИ версии проекта. Ничего не было изменено, только проверено запускается проект или нет. Текст ниже также оставлен без изменений.

## Personnel Registry

Информационная система учета кадров предприятия.

### Стек

- Python 3.11+
- FastAPI + Jinja2 — web-интерфейс
- PyQt6 — desktop-интерфейс
- SQLAlchemy 2 + psycopg — работа с PostgreSQL
- PostgreSQL 16
- Docker Compose — запуск БД
- Uvicorn — web-сервер

Проект рассчитан на разработку в VS Code под Windows и развертывание/запуск в Kali Linux 2025 внутри VirtualBox.

### Функциональность

Реализованы основные справочники:

- подразделения с иерархией;
- типы подразделений;
- сотрудники;
- типы сотрудников;
- помещения;
- доступ сотрудников в помещения;
- рабочий кабинет сотрудника;
- начальник сотрудника;
- подчиненные сотрудники;
- руководитель подразделения;
- вышестоящее подразделение;
- web-формы CRUD;
- базовые отчеты;
- PyQt6 desktop-клиент для запуска web-интерфейса в отдельном окне.

### Структура

```text
personnel-registry/
├── app/
│   ├── main.py
│   ├── database.py
│   ├── models.py
│   ├── schemas.py
│   ├── services.py
│   ├── desktop.py
│   ├── templates/
│   │   ├── base.html
│   │   ├── index.html
│   │   ├── employees.html
│   │   ├── employee_form.html
│   │   ├── departments.html
│   │   ├── department_form.html
│   │   ├── rooms.html
│   │   ├── room_form.html
│   │   └── reports.html
│   └── static/
│       └── style.css
├── db/
│   ├── schema.sql
│   └── seed.sql
├── scripts/
│   └── init_db.py
├── .env.example
├── .gitignore
├── docker-compose.yml
├── requirements.txt
└── README.md
```

### 1. Разработка в Windows

Установить Python 3.11+, PostgreSQL не требуется локально, если используется Docker.

```powershell
py -3.11 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Для локального запуска web-приложения необходим PostgreSQL. Проще всего:

```powershell
docker compose up -d db
```

Создать `.env` из `.env.example`.

```powershell
copy .env.example .env
```

Инициализировать БД:

```powershell
python scripts/init_db.py
```

Запуск:

```powershell
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Открыть:

```text
http://127.0.0.1:8000
```

PyQt-клиент:

```powershell
python -m app.desktop
```

### 2. Развертывание в Kali 2025

Обновление:

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip git docker.io docker-compose-plugin
sudo systemctl enable --now docker
```

Клонирование:

```bash
git clone <URL_ВАШЕГО_РЕПОЗИТОРИЯ> personnel_registry
cd personnel_registry
```

Создание окружения:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Создать `.env`:

```bash
cp .env.example .env
```

Запустить PostgreSQL:

```bash
docker compose up -d db
```

Инициализировать БД:

```bash
python3 scripts/init_db.py
```

Запустить web:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

После этого приложение слушает все сетевые интерфейсы ВМ.

### 3. VirtualBox: доступ с Windows 11

Рекомендуемый режим — **Сетевой мост (Bridged Adapter)**.

1. Выключить ВМ.
2. VirtualBox → Settings → Network.
3. Adapter 1 → Enable Network Adapter.
4. Attached to → Bridged Adapter.
5. Выбрать физический сетевой адаптер Windows.
6. Запустить Kali.
7. Узнать IP:

```bash
ip -4 addr
```

Например:

```text
192.168.1.120
```

Запустить приложение:

```bash
source .venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

На Windows 11 открыть:

```text
http://192.168.1.120:8000
```

IP является примером. Использовать фактический IPv4-адрес Kali.

Если включен UFW/firewalld, разрешить TCP 8000. Для Kali обычно достаточно проверить отсутствие блокирующего firewall:

```bash
sudo ss -lntp | grep 8000
```

На Windows можно проверить:

```powershell
Test-NetConnection 192.168.1.120 -Port 8000
```

### 4. Запуск PyQt

На Kali с графической средой:

```bash
source .venv/bin/activate
python3 -m app.desktop
```

По умолчанию desktop-клиент открывает:

```text
http://127.0.0.1:8000
```

Если PyQt запускается на другой машине, изменить `WEB_URL`:

```bash
export WEB_URL=http://192.168.1.120:8000
python3 -m app.desktop
```

### 5. База данных

Основные таблицы:

- `department_type`
- `employee_type`
- `room`
- `department`
- `employee`
- `employee_room`

Иерархии реализованы внешними ключами на те же таблицы:

```text
department.parent_id -> department.id
employee.manager_id -> employee.id
```

Связь сотрудника с помещениями является many-to-many:

```text
employee <-> employee_room <-> room
```

Рабочий кабинет хранится как:

```text
employee.work_room_id -> room.id
```

Руководитель подразделения:

```text
department.head_id -> employee.id
```

Для циклов в иерархии предусмотрены проверки на уровне приложения.

### 6. Git

Перед первым push:

```bash
git init
git add .
git commit -m "Initial personnel registry project"
git branch -M main
git remote add origin <URL_ВАШЕГО_РЕПОЗИТОРИЯ>
git push -u origin main
```

`.env` не добавляется в Git. В репозитории хранится только `.env.example`.

### 7. Сброс БД

Если нужно полностью пересоздать БД:

```bash
docker compose down -v
docker compose up -d db
python3 scripts/init_db.py
```