#!/usr/bin/env python3

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
ENV_FILE = ROOT / ".env"
REQUIREMENTS = ROOT / "requirements.txt"
COMPOSE_FILE = ROOT / "docker-compose.yml"

# ANSI colors
RED = "\033[31m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
RESET = "\033[0m"


def color(text: str, code: str) -> str:
    return f"{code}{text}{RESET}"


def info(message: str) -> None:
    print(message)


def ok(message: str) -> None:
    print(color(f"[OK] {message}", GREEN))


def warn(message: str) -> None:
    print(color(f"[ВНИМАНИЕ] {message}", YELLOW))


def error(message: str) -> None:
    print(color(f"[ОШИБКА] {message}", RED))


def run(
    command: list[str],
    *,
    description: str,
    quiet: bool = True,
    check: bool = True,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess:
    info(f"{description}...")
    try:
        result = subprocess.run(
            command,
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE if quiet else None,
            stderr=subprocess.PIPE if quiet else None,
            env=env,
        )
    except FileNotFoundError:
        error(f"Не найдена команда: {command[0]}")
        raise SystemExit(1)

    if result.returncode != 0:
        error(f"{description}: команда завершилась с кодом {result.returncode}.")
        if quiet:
            details = (result.stderr or result.stdout or "").strip()
            if details:
                print(details[-5000:])
        if check:
            raise SystemExit(result.returncode)
    else:
        ok(description)
    return result


def detected_os() -> str:
    if platform.system() == "Windows":
        return "windows"
    if platform.system() == "Linux":
        return "linux"
    return "unsupported"


def ask_os() -> str:
    actual = detected_os()
    if actual == "unsupported":
        error("Поддерживаются только Windows и Linux.")
        raise SystemExit(1)

    print("Выберите целевую операционную систему:")
    print("1 — Windows")
    print("2 — Linux")
    choice = input("Ваш выбор [1/2]: ").strip()

    selected = {"1": "windows", "2": "linux"}.get(choice)
    if selected is None:
        error("Неверный выбор.")
        raise SystemExit(1)

    if selected != actual:
        error(
            "Выбрана другая ОС. Скрипт необходимо запускать непосредственно "
            "в целевой Windows или Linux-системе."
        )
        raise SystemExit(1)
    return selected


def confirm(prompt: str, expected: str = "ДА") -> bool:
    return input(f"{prompt} Для подтверждения введите «{expected}»: ").strip() == expected


def docker_prefix(os_name: str) -> list[str]:
    if os_name == "linux" and os.geteuid() != 0:
        if shutil.which("sudo") is None:
            error("Для управления Docker требуются права root или команда sudo.")
            raise SystemExit(1)
        return ["sudo", "docker"]
    return ["docker"]


def compose_command(os_name: str) -> list[str]:
    prefix = docker_prefix(os_name)
    probe = subprocess.run(
        prefix + ["compose", "version"],
        cwd=ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if probe.returncode == 0:
        return prefix + ["compose"]

    legacy = shutil.which("docker-compose")
    if legacy:
        if os_name == "linux" and os.geteuid() != 0:
            # docker-compose also needs access to the Docker socket.
            return ["sudo", legacy]
        return [legacy]

    error("Не найден Docker Compose. Установите Docker Compose и повторите запуск.")
    raise SystemExit(1)


def install_linux_system_dependencies() -> None:
    if shutil.which("apt-get") is None:
        error("Автоматическая установка системных пакетов поддерживается через apt-get.")
        raise SystemExit(1)

    run(["sudo", "apt-get", "update", "-qq"], description="Обновление списка пакетов")
    packages = [
        "python3",
        "python3-venv",
        "python3-pip",
        "ca-certificates",
        "curl",
    ]
    if shutil.which("docker") is None:
        packages.append("docker.io")

    run(
        ["sudo", "apt-get", "install", "-y", "-qq"] + packages,
        description="Установка системных зависимостей",
        quiet=True,
    )

    # Compose v2 is preferred. If it is absent, try distro packages.
    compose_ok = subprocess.run(
        ["docker", "compose", "version"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    ).returncode == 0 if shutil.which("docker") else False

    if not compose_ok and shutil.which("docker-compose") is None:
        installed = subprocess.run(
            ["sudo", "apt-get", "install", "-y", "-qq", "docker-compose"],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        if installed.returncode != 0:
            run(
                ["sudo", "apt-get", "install", "-y", "-qq", "docker-compose-plugin"],
                description="Установка Docker Compose Plugin",
                quiet=True,
            )

    if shutil.which("systemctl"):
        run(
            ["sudo", "systemctl", "enable", "--now", "docker"],
            description="Запуск и включение Docker",
            check=False,
        )


def install_windows_system_dependencies() -> None:
    if shutil.which("winget") is None:
        warn("winget не найден. Установите Docker Desktop вручную:")
        info("https://docs.docker.com/desktop/setup/install/windows-install/")
        info("После установки запустите Docker Desktop и повторите deploy.py.")
        raise SystemExit(1)

    if shutil.which("docker") is None:
        run(
            [
                "winget", "install", "--id", "Docker.DockerDesktop",
                "--exact", "--accept-package-agreements",
                "--accept-source-agreements",
            ],
            description="Установка Docker Desktop",
            quiet=True,
            check=False,
        )
        if shutil.which("docker") is None:
            warn("После установки Docker Desktop может потребоваться перезапуск терминала или Windows.")
            warn("Запустите Docker Desktop, дождитесь его готовности и повторите deploy.py.")
            raise SystemExit(1)
    else:
        ok("Команда Docker уже установлена")

    if shutil.which("python") is None and shutil.which("py") is None:
        error("Python не найден. Установите Python 3.11 или новее с python.org.")
        raise SystemExit(1)


def ensure_docker(os_name: str) -> list[str]:
    if shutil.which("docker") is None:
        error("Docker не найден в PATH.")
        raise SystemExit(1)

    prefix = docker_prefix(os_name)
    result = subprocess.run(
        prefix + ["info"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if result.returncode != 0:
        error("Docker Engine недоступен.")
        if os_name == "windows":
            warn("Запустите Docker Desktop, дождитесь состояния Engine running и повторите скрипт.")
        else:
            warn("Проверьте службу Docker: sudo systemctl start docker")
            print((result.stderr or result.stdout or "")[-3000:])
        raise SystemExit(1)

    ok("Docker Engine доступен")
    return prefix


def create_env_file() -> None:
    if ENV_FILE.exists():
        ok("Файл .env уже существует — оставляем его без изменений")
        return

    content = (
        "DATABASE_URL=postgresql+psycopg://enterprise_hr_system:enterprise@127.0.0.1:5432/enterprise_hr_system\n"
        "APP_HOST=0.0.0.0\n"
        "APP_PORT=8000\n"
    )
    ENV_FILE.write_text(content, encoding="utf-8")
    ok("Создан файл .env с настройками проекта")


def python_in_venv() -> Path:
    if os.name == "nt":
        return VENV / "Scripts" / "python.exe"
    return VENV / "bin" / "python"


def create_virtual_environment() -> Path:
    if not REQUIREMENTS.exists():
        error("В корне проекта не найден requirements.txt.")
        raise SystemExit(1)

    if not VENV.exists():
        run(
            [sys.executable, "-m", "venv", str(VENV)],
            description="Создание виртуального окружения",
            quiet=True,
        )
    else:
        ok("Виртуальное окружение .venv уже существует")

    py = python_in_venv()
    run(
        [str(py), "-m", "pip", "install", "--upgrade", "pip", "--quiet"],
        description="Обновление pip",
        quiet=True,
    )
    run(
        [str(py), "-m", "pip", "install", "--quiet", "-r", str(REQUIREMENTS)],
        description="Установка Python-зависимостей",
        quiet=True,
    )
    return py


def start_database(os_name: str) -> None:
    compose = compose_command(os_name)
    run(
        compose + ["pull", "--quiet"],
        description="Загрузка образа PostgreSQL",
        quiet=True,
    )
    run(
        compose + ["up", "-d", "db"],
        description="Создание и запуск контейнера PostgreSQL",
        quiet=True,
    )

    prefix = docker_prefix(os_name)
    container = "enterprise_hr_system_db"
    for _ in range(30):
        result = subprocess.run(
            prefix + [
                "inspect", "--format", "{{.State.Health.Status}}", container
            ],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
        status = result.stdout.strip()
        if status == "healthy":
            ok("PostgreSQL готов к подключению")
            return
        if status == "unhealthy":
            error("Контейнер PostgreSQL запущен, но проверка готовности завершилась ошибкой.")
            run(
                compose + ["logs", "--tail=50", "db"],
                description="Журнал PostgreSQL",
                quiet=False,
                check=False,
            )
            raise SystemExit(1)
        time.sleep(2)

    warn("PostgreSQL ещё не подтвердил готовность. Проверьте: docker compose logs db")


def print_help(os_name: str) -> None:
    py = python_in_venv()
    info("\nУстановка завершена. Команды запуска:")
    if os_name == "windows":
        info("Web-сервер:")
        info(r"  .venv\Scripts\python.exe -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload")
        info("Настольное приложение (во втором терминале):")
        info(r"  .venv\Scripts\python.exe desktop\main.py")
        info("Остановка базы:")
        info("  docker compose stop")
    else:
        info("Web-сервер:")
        info("  .venv/bin/python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload")
        info("Настольное приложение (во втором терминале):")
        info("  .venv/bin/python desktop/main.py")
        info("Остановка базы:")
        info("  sudo docker compose stop")
    info("Web-интерфейс: http://127.0.0.1:8000")
    info("Проверка API:   http://127.0.0.1:8000/health")
    info("Для остановки Web-сервера нажмите Ctrl+C.")


def uninstall(os_name: str) -> None:
    warn("Будет удалено виртуальное окружение .venv, а контейнер приложения будет остановлен.")
    warn("Исходный код, .env и SQL-файлы останутся на месте.")
    if not confirm("Продолжить удаление приложения?", "DELETE"):
        info("Удаление отменено.")
        return

    if COMPOSE_FILE.exists() and shutil.which("docker"):
        compose = compose_command(os_name)
        run(compose + ["down"], description="Остановка и удаление контейнера", check=False)

    if VENV.exists():
        shutil.rmtree(VENV, ignore_errors=True)
        ok("Виртуальное окружение удалено")
    else:
        info("Виртуальное окружение не найдено.")

    warn("Данные PostgreSQL в Docker volume не удалены.")
    if confirm("Удалить базу данных PostgreSQL?", "DELETE"):
        compose = compose_command(os_name)
        run(
            compose + ["down", "-v"],
            description="Удаление Docker-тома PostgreSQL и всех данных",
            check=False,
        )
        warn("Docker-том с данными базы удалён.")
    else:
        info("Данные PostgreSQL сохранены в Docker volume.")

    ok("Удаление завершено. Системные пакеты Docker и Python не удалялись.")


def main() -> None:
    if not COMPOSE_FILE.exists():
        error("Запустите скрипт из корневой папки enterprise-hr-system.")
        raise SystemExit(1)

    os_name = ask_os()
    print("\nДействие:")
    print("1 — install")
    print("2 — uninstall")
    action = input("Ваш выбор [1/2]: ").strip()

    if action == "2":
        uninstall(os_name)
        return
    if action != "1":
        error("Неверный выбор.")
        raise SystemExit(1)

    if os_name == "linux":
        install_linux_system_dependencies()
    else:
        install_windows_system_dependencies()

    ensure_docker(os_name)
    create_env_file()
    create_virtual_environment()
    start_database(os_name)
    print_help(os_name)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        warn("Операция прервана пользователем.")
        raise SystemExit(130)