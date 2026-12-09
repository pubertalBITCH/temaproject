"""Загрузка конфигурации и секретов из .env."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Корневая директория проекта (temaproject) — родительская папка core/
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Загружаем переменные из .env в os.environ
load_dotenv(dotenv_path=PROJECT_ROOT / ".env")


def get(name: str, default=None):
    """Удобный доступ к переменной окружения (строка)."""
    return os.environ.get(name, default)


def get_bool(name: str, default: bool = False) -> bool:
    """Переменная в виде булева значения (True/False)."""
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def get_int(name: str, default: int = 0) -> int:
    """Переменная в виде целого числа."""
    value = os.environ.get(name)
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


if __name__ == "__main__":
    # Тест загрузки: выводим загруженные значения
    print("config.py загружен из:", PROJECT_ROOT / ".env")
    print("TELEGRAM_BOT_TOKEN =", get("TELEGRAM_BOT_TOKEN"))
    print("OPENAI_API_KEY =", get("OPENAI_API_KEY"))
    print("DEBUG =", get_bool("DEBUG"))
