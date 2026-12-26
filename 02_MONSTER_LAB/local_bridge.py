#!/usr/bin/env python3
"""Local Bridge — неубиваемый шлюз для AnyModel с каскадным фолбэком.

Features:
- Многоступенчатый каскад моделей при 429/503
- Авто-сжатие контекста при HTTP 413
- Авто-блокировка ключей при HTTP 401
- Монтирование dashboard UI на /ui
- Поддержка streaming (SSE) в формате OpenAI
- Загрузка API ключей из .env файлов
- Полный каталог моделей из opencode.json (все провайдеры)
- Загрузка живого списка моделей из GET https://anymodel.org/v1/models (кэш 10 мин)
- Импорт исторической телеметрии из data/ai_router_stats.db (gemini_ai.py)
- Фильтрация monster/auto и */auto мета-алиасов из каталога
- Сортировка каталога по убыванию рейтинга + кол-ву запросов
- Фильтры: Все / Бесплатные / Платные AnyModel
- Сохранение телеметрии в SQLite + JSON (история не теряется при рестарте)
"""
from __future__ import annotations

import asyncio
import json
import os
import sqlite3
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, AsyncIterator
from aiohttp import web, ClientSession, ClientResponseError

# === ЗАГРУЗКА .ENV ===
def load_env_files() -> None:
    """????????? ?????????? ?? .env ?????? ? fallback ?? opencode.json."""
    env_paths = [
        Path(__file__).parent.parent / ".env",
        Path(__file__).parent / ".env",
        Path.cwd() / ".env",
    ]
    env_keys = ["ANYMODEL_API_KEY", "GROQ_API_KEY", "GEMINI_API_KEY"]
    for env_path in env_paths:
        if not env_path.exists():
            continue
        try:
            with open(env_path, encoding="utf-8-sig") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    key, _, value = line.partition("=")
                    key = key.strip()
                    value = value.strip().strip('"').strip("'")
                    if key in env_keys and value and not os.environ.get(key):
                        os.environ[key] = value
        except Exception:
            pass

    if not os.environ.get("ANYMODEL_API_KEY"):
        for cfg_p in (
            Path(__file__).parent.parent / "opencode.json",
            Path.home() / ".config" / "opencode" / "opencode.json",
        ):
            if cfg_p.exists():
                try:
                    data = json.loads(cfg_p.read_text(encoding="utf-8-sig"))
                    k = (data.get("provider", {}).get("anymodel", {}).get("options", {}).get("apiKey") or "").strip()
                    if k and k.startswith("sk-"):
                        os.environ["ANYMODEL_API_KEY"] = k
                        break
                except Exception:
                    pass


load_env_files()


BRIDGE_PORT = 8045
ANYMODEL_BASE_URL = "https://anymodel.org/v1"

# Пути к конфигурации и телеметрии
OPENCODE_CONFIG_PATH = Path(__file__).parent.parent / "opencode.json"
TELEMETRY_DIR = Path(__file__).parent
TELEMETRY_JSON_PATH = TELEMETRY_DIR / "router_telemetry.json"
TELEMETRY_DB_PATH = TELEMETRY_DIR / "ai_router_stats.db"

# Путь к БД gemini_ai.py (data/ai_router_stats.db) — импортируем историю
_GEMINI_DB_CANDIDATES = [
    Path(__file__).parent.parent / "data" / "ai_router_stats.db",
    Path(__file__).parent.parent.parent / "data" / "ai_router_stats.db",
    Path.cwd() / "data" / "ai_router_stats.db",
]

# Каскад моделей для фолбэка (базовый порядок, будет расширен из opencode.json)
MODEL_CASCADE = [
    "ag/gemini-3-flash",
    "google/gemini-2.5-pro",
    "anthropic/claude-sonnet-4",
    "openai/gpt-4o",
]

# Профили моделей по сложности задачи (СЭР ВИЖН v2.0: Светофор 80/20)
FAST_GREEN_MODELS = {
    "am/free",
    "deepseek/deepseek-chat",
    "google/gemini-2.5-flash",
    "ag/gemini-3-flash",
    "glm/glm-4.7",
}

HEAVY_RED_MODELS = {
    "anthropic/claude-sonnet-4",
    "google/gemini-2.5-pro",
    "openai/gpt-4o",
    "glm/glm-5",
}

# Надёжные модели AnyModel (высокий приоритет при отсутствии статистики)
RELIABLE_MODELS = {
    "anthropic/claude-sonnet-4",
    "google/gemini-2.5-pro",
    "openai/gpt-4o",
    "ag/gemini-3-flash",
}


def detect_task_tier(messages: list[dict[str, Any]], headers: Any = None) -> str:
    """Определяет уровень сложности запроса: 'red' ([HEAVY]/🔴), 'green' (🟢) или 'auto'."""
    if headers:
        tier_hdr = str(headers.get("X-Task-Tier", "") or headers.get("X-Traffic-Light", "")).strip().lower()
        if tier_hdr in {"red", "heavy"}:
            return "red"
        if tier_hdr in {"green", "fast", "eco"}:
            return "green"
    text_chunks: list[str] = []
    for msg in messages[-3:]:
        content = msg.get("content", "")
        if isinstance(content, str):
            text_chunks.append(content)
        elif isinstance(content, list):
            for part in content:
                if isinstance(part, dict) and part.get("type") == "text":
                    text_chunks.append(str(part.get("text", "")))
    joined = "\n".join(text_chunks)
    if "[HEAVY]" in joined or "🔴" in joined:
        return "red"
    if "🟢" in joined or "[GREEN]" in joined:
        return "green"
    return "auto"


def apply_tier_priority(ranked_models: list[str], tier: str) -> list[str]:
    """Перестраивает каскад моделей под Светофор 80/20 (green -> эконом/быстрые, red -> флагманы)."""
    if tier == "green":
        preferred = [m for m in ranked_models if m in FAST_GREEN_MODELS]
        rest = [m for m in ranked_models if m not in FAST_GREEN_MODELS]
        return preferred + rest
    if tier == "red":
        preferred = [m for m in ranked_models if m in HEAVY_RED_MODELS]
        rest = [m for m in ranked_models if m not in HEAVY_RED_MODELS]
        return preferred + rest
    return ranked_models

# Таймаут на попытку запроса (секунды)
REQUEST_TIMEOUT = 25

# Время блокировки ключа при 401 (секунды)
KEY_BAN_DURATION = 3600

# Сколько сообщений сохранять при обрезке (последние N)
CONTEXT_KEEP_LAST = 6

# Кэш живых моделей AnyModel API (10 минут)
_ANYMODEL_LIVE_CACHE: dict[str, Any] | None = None
_ANYMODEL_LIVE_CACHE_TIME: float = 0.0
ANYMODEL_CACHE_TTL = 600  # 10 минут

# Известные бесплатные модели AnyModel (по id-префиксам или точным именам)
_FREE_MODEL_PATTERNS = {
    "am/free", "glm/glm-4.7", "glm/glm-5", "deepseek/deepseek-chat",
    "google/gemini-2.5-flash", "ag/gemini-3-flash",
}


def _is_auto_alias(model_id: str) -> bool:
    """True если это мета-алиас вида */auto или monster/auto."""
    parts = model_id.split("/")
    return len(parts) >= 2 and parts[-1].lower() == "auto"


# === SQLITE TELEMETRY STORAGE ===
def init_telemetry_db() -> None:
    """Создаёт таблицы телеметрии, если не существуют."""
    conn = sqlite3.connect(TELEMETRY_DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL,
            model TEXT NOT NULL,
            status TEXT NOT NULL,
            latency_ms INTEGER,
            cost_usd REAL,
            rating INTEGER,
            error_type TEXT,
            input_tokens INTEGER,
            output_tokens INTEGER
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS model_stats (
            model TEXT PRIMARY KEY,
            total_requests INTEGER DEFAULT 0,
            successes INTEGER DEFAULT 0,
            total_latency_ms INTEGER DEFAULT 0,
            total_cost_usd REAL DEFAULT 0,
            sum_ratings INTEGER DEFAULT 0,
            count_ratings INTEGER DEFAULT 0,
            last_updated TEXT
        )
    """)
    
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_requests_model ON requests(model)
    """)
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_requests_ts ON requests(ts)
    """)
    
    conn.commit()
    conn.close()


def _import_gemini_db_history() -> None:
    """Импортирует историю из data/ai_router_stats.db (gemini_ai.py) в локальную БД.
    
    Таблица provider_stats → наша model_stats / requests.
    Таблица response_ratings → наша model_stats (рейтинги).
    Запускается один раз при старте; повторный импорт не дублирует данные.
    """
    source_db: Path | None = None
    for candidate in _GEMINI_DB_CANDIDATES:
        if candidate.exists():
            source_db = candidate
            break
    
    if source_db is None:
        return
    
    try:
        src = sqlite3.connect(str(source_db))
        src.row_factory = sqlite3.Row
        dst = sqlite3.connect(str(TELEMETRY_DB_PATH))
        
        # Проверяем, была ли уже выполнена импортировка
        dst_cur = dst.cursor()
        dst_cur.execute("SELECT COUNT(*) FROM model_stats")
        already = dst_cur.fetchone()[0]
        if already > 0:
            src.close()
            dst.close()
            return
        
        src_cur = src.cursor()
        
        # Импортируем из provider_stats → model_stats + requests
        try:
            src_cur.execute("""
                SELECT provider, model,
                       COUNT(*) as total,
                       SUM(success) as successes,
                       SUM(latency_ms) as total_latency,
                       SUM(cost_cents) as total_cost
                FROM provider_stats
                GROUP BY provider, model
            """)
            rows = src_cur.fetchall()
        except Exception:
            rows = []
        
        ts_now = time.strftime("%Y-%m-%d %H:%M:%S")
        for row in rows:
            model = row["model"]
            if _is_auto_alias(model):
                continue
            dst_cur.execute("""
                INSERT INTO model_stats
                    (model, total_requests, successes, total_latency_ms, total_cost_usd,
                     sum_ratings, count_ratings, last_updated)
                VALUES (?, ?, ?, ?, ?, 0, 0, ?)
                ON CONFLICT(model) DO UPDATE SET
                    total_requests = total_requests + ?,
                    successes = successes + ?,
                    total_latency_ms = total_latency_ms + ?,
                    total_cost_usd = total_cost_usd + ?,
                    last_updated = ?
            """, (
                model,
                int(row["total"] or 0),
                int(row["successes"] or 0),
                int(row["total_latency"] or 0),
                float(row["total_cost"] or 0) / 100.0,  # центы → доллары
                ts_now,
                # ON CONFLICT values:
                int(row["total"] or 0),
                int(row["successes"] or 0),
                int(row["total_latency"] or 0),
                float(row["total_cost"] or 0) / 100.0,
                ts_now,
            ))
        
        # Импортируем оценки из response_ratings → model_stats
        try:
            src_cur.execute("""
                SELECT model,
                       COUNT(*) as cnt,
                       SUM(rating) as sum_r
                FROM response_ratings
                GROUP BY model
            """)
            rating_rows = src_cur.fetchall()
        except Exception:
            rating_rows = []
        
        for row in rating_rows:
            model = row["model"]
            if _is_auto_alias(model):
                continue
            dst_cur.execute("""
                INSERT INTO model_stats
                    (model, total_requests, successes, total_latency_ms, total_cost_usd,
                     sum_ratings, count_ratings, last_updated)
                VALUES (?, 0, 0, 0, 0, ?, ?, ?)
                ON CONFLICT(model) DO UPDATE SET
                    sum_ratings = sum_ratings + ?,
                    count_ratings = count_ratings + ?,
                    last_updated = ?
            """, (
                model,
                int(row["sum_r"] or 0),
                int(row["cnt"] or 0),
                ts_now,
                int(row["sum_r"] or 0),
                int(row["cnt"] or 0),
                ts_now,
            ))
        
        # Импортируем последние 200 запросов из provider_stats → requests
        try:
            src_cur.execute("""
                SELECT provider, model,
                       datetime(timestamp, 'unixepoch') as ts,
                       success, latency_ms, error_code,
                       cost_cents
                FROM provider_stats
                ORDER BY timestamp DESC
                LIMIT 200
            """)
            req_rows = src_cur.fetchall()
        except Exception:
            req_rows = []
        
        for row in req_rows:
            model = row["model"]
            if _is_auto_alias(model):
                continue
            dst_cur.execute("""
                INSERT INTO requests
                    (ts, model, status, latency_ms, cost_usd, rating, error_type)
                VALUES (?, ?, ?, ?, ?, NULL, ?)
            """, (
                row["ts"] or ts_now,
                model,
                "success" if row["success"] else "error",
                int(row["latency_ms"] or 0),
                float(row["cost_cents"] or 0) / 100.0,
                str(row["error_code"]) if row["error_code"] else None,
            ))
        
        dst.commit()
        src.close()
        dst.close()
        print(f"[telemetry] Импортирована история из {source_db}")
    except Exception as e:
        print(f"[telemetry] Ошибка импорта из gemini DB: {e}")


def save_request_to_db(
    model: str,
    status: str,
    latency_ms: int | None = None,
    cost_usd: float | None = None,
    rating: int | None = None,
    error_type: str | None = None,
    input_tokens: int | None = None,
    output_tokens: int | None = None,
) -> None:
    """Сохраняет запрос в SQLite базу."""
    if _is_auto_alias(model):
        return
    try:
        conn = sqlite3.connect(TELEMETRY_DB_PATH)
        cursor = conn.cursor()
        
        ts = time.strftime("%Y-%m-%d %H:%M:%S")
        
        cursor.execute("""
            INSERT INTO requests (ts, model, status, latency_ms, cost_usd, rating, error_type, input_tokens, output_tokens)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (ts, model, status, latency_ms, cost_usd, rating, error_type, input_tokens, output_tokens))
        
        cursor.execute("""
            INSERT INTO model_stats (model, total_requests, successes, total_latency_ms, total_cost_usd, sum_ratings, count_ratings, last_updated)
            VALUES (?, 1, ?, ?, ?, ?, 1, ?)
            ON CONFLICT(model) DO UPDATE SET
                total_requests = total_requests + 1,
                successes = successes + ?,
                total_latency_ms = total_latency_ms + ?,
                total_cost_usd = total_cost_usd + ?,
                sum_ratings = sum_ratings + ?,
                count_ratings = count_ratings + ?,
                last_updated = ?
        """, (
            model,
            1 if status == "success" else 0,
            latency_ms or 0,
            cost_usd or 0,
            rating or 0,
            ts,
            1 if status == "success" else 0,
            latency_ms or 0,
            cost_usd or 0,
            rating or 0,
            1 if rating else 0,
            ts,
        ))
        
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"[telemetry] Error saving to DB: {e}")


def load_model_stats_from_db() -> dict[str, dict[str, Any]]:
    """Загружает агрегированную статистику моделей из SQLite."""
    result: dict[str, dict[str, Any]] = {}
    try:
        conn = sqlite3.connect(TELEMETRY_DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT model, total_requests, successes, total_latency_ms, total_cost_usd, sum_ratings, count_ratings
            FROM model_stats
        """)
        
        for row in cursor.fetchall():
            model, total, successes, total_latency, total_cost, sum_ratings, count_ratings = row
            if _is_auto_alias(model):
                continue
            result[model] = {
                "total": total,
                "successes": successes,
                "latencies_ms": [total_latency] if total_latency > 0 else [],
                "costs_usd": [total_cost] if total_cost > 0 else [],
                "ratings": [sum_ratings / count_ratings] if count_ratings > 0 else [],
            }
        
        conn.close()
    except Exception:
        pass
    
    return result


def load_recent_requests_from_db(limit: int = 50) -> list[dict[str, Any]]:
    """Загружает последние N запросов из SQLite."""
    result: list[dict[str, Any]] = []
    try:
        conn = sqlite3.connect(TELEMETRY_DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT ts, model, status, latency_ms, cost_usd, rating, error_type
            FROM requests
            ORDER BY id DESC
            LIMIT ?
        """, (limit,))
        
        for row in cursor.fetchall():
            ts, model, status, latency_ms, cost_usd, rating, error_type = row
            if _is_auto_alias(model):
                continue
            result.append({
                "ts": ts,
                "model": model,
                "status": status,
                "latency_ms": latency_ms,
                "cost_usd": cost_usd,
                "rating": rating,
                "error_type": error_type,
            })
        
        conn.close()
    except Exception:
        pass
    
    return result


def save_telemetry_json(data: dict[str, Any]) -> None:
    """Сохраняет телеметрию в JSON файл."""
    try:
        TELEMETRY_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(TELEMETRY_JSON_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[telemetry] Error saving JSON: {e}")


def load_telemetry_json() -> dict[str, Any]:
    """Загружает телеметрию из JSON файла."""
    try:
        if TELEMETRY_JSON_PATH.exists():
            with open(TELEMETRY_JSON_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception:
        pass
    return {"router_mode": "auto", "models": {}, "requests": []}


def merge_all_telemetry() -> dict[str, Any]:
    """Объединяет телеметрию из JSON, SQLite и оперативной памяти."""
    json_data = load_telemetry_json()
    db_stats = load_model_stats_from_db()
    db_requests = load_recent_requests_from_db()
    
    models: dict[str, Any] = {}
    
    for model, stats in json_data.get("models", {}).items():
        if not _is_auto_alias(model):
            models[model] = stats.copy()
    
    for model, stats in db_stats.items():
        if _is_auto_alias(model):
            continue
        if model not in models:
            models[model] = stats
        else:
            existing = models[model]
            existing.setdefault("ratings", [])
            existing.setdefault("latencies_ms", [])
            existing.setdefault("costs_usd", [])
            existing["total"] = max(existing.get("total", 0), stats.get("total", 0))
            existing["successes"] = max(existing.get("successes", 0), stats.get("successes", 0))
    
    requests = json_data.get("requests", []) + db_requests
    
    return {
        "router_mode": json_data.get("router_mode", "auto"),
        "models": models,
        "requests": requests[-100:],
        "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }


# Инициализируем БД и импортируем историю при старте
init_telemetry_db()
_import_gemini_db_history()


# === ЗАГРУЗКА ЖИВЫХ МОДЕЛЕЙ ИЗ ANYMODEL API (кэш 10 мин) ===
async def _fetch_anymodel_live_models_async() -> dict[str, dict[str, Any]]:
    """Загружает список моделей из GET https://anymodel.org/v1/models."""
    global _ANYMODEL_LIVE_CACHE, _ANYMODEL_LIVE_CACHE_TIME
    
    now = time.time()
    if (_ANYMODEL_LIVE_CACHE is not None and
            now - _ANYMODEL_LIVE_CACHE_TIME < ANYMODEL_CACHE_TTL):
        return _ANYMODEL_LIVE_CACHE
    
    api_key = os.environ.get("ANYMODEL_API_KEY", "")
    if not api_key:
        return _ANYMODEL_LIVE_CACHE or {}
    
    try:
        async with ClientSession() as session:
            async with session.get(
                f"{ANYMODEL_BASE_URL}/models",
                headers={"Authorization": f"Bearer {api_key}"},
                timeout=10,
            ) as resp:
                if resp.status != 200:
                    return _ANYMODEL_LIVE_CACHE or {}
                data = await resp.json()
    except Exception as e:
        print(f"[anymodel] Не удалось загрузить список моделей: {e}")
        return _ANYMODEL_LIVE_CACHE or {}
    
    result: dict[str, dict[str, Any]] = {}
    items = data if isinstance(data, list) else data.get("data", [])
    
    for item in items:
        if not isinstance(item, dict):
            continue
        model_id = str(item.get("id") or "").strip()
        if not model_id or _is_auto_alias(model_id):
            continue
        
        # Определяем платность
        pricing = item.get("pricing", {})
        is_free = False
        if isinstance(pricing, dict):
            prompt_price = float(pricing.get("prompt", 1) or 1)
            is_free = prompt_price == 0.0
        # Также проверяем по известным бесплатным паттернам
        if any(model_id.startswith(p) or model_id == p for p in _FREE_MODEL_PATTERNS):
            is_free = True
        
        result[model_id] = {
            "name": str(item.get("name") or model_id),
            "provider": "anymodel",
            "provider_display": "AnyModel",
            "model_id": model_id,
            "is_free": is_free,
            "context_length": item.get("context_length"),
            "source": "anymodel_api",
        }
    
    if result:
        _ANYMODEL_LIVE_CACHE = result
        _ANYMODEL_LIVE_CACHE_TIME = now
    
    return result


# === ЗАГРУЗКА МОДЕЛЕЙ ИЗ OPENCODE.JSON ===
def load_all_models_from_opencode() -> dict[str, dict[str, Any]]:
    """Загружает ВСЕ модели из opencode.json, исключая */auto алиасы."""
    models: dict[str, dict[str, Any]] = {}
    
    if OPENCODE_CONFIG_PATH.exists():
        try:
            raw = OPENCODE_CONFIG_PATH.read_text(encoding="utf-8")
            data = json.loads(raw)
            providers = data.get("provider", {})
            
            for provider_name, provider_data in providers.items():
                if not isinstance(provider_data, dict):
                    continue
                    
                provider_models = provider_data.get("models", {})
                provider_display_name = provider_data.get("name", provider_name)
                
                for model_id, model_config in provider_models.items():
                    # Формируем полный идентификатор
                    if "/" in model_id:
                        full_id = model_id
                    else:
                        full_id = f"{provider_name}/{model_id}"
                    
                    # Исключаем monster/auto и любые */auto алиасы
                    if _is_auto_alias(full_id):
                        continue
                    
                    models[full_id] = {
                        "name": model_config.get("name", model_id) if isinstance(model_config, dict) else str(model_config),
                        "provider": provider_name,
                        "provider_display": provider_display_name,
                        "model_id": model_id,
                        "is_free": full_id in _FREE_MODEL_PATTERNS,
                        "source": "opencode",
                    }
        except Exception as e:
            print(f"[config] Error loading opencode.json: {e}")
    
    return models


def get_model_cascade_list() -> list[str]:
    """Возвращает список всех моделей для каскада (без auto-алиасов)."""
    all_models = load_all_models_from_opencode()
    
    cascade = MODEL_CASCADE.copy()
    
    for model_id in all_models.keys():
        if model_id not in cascade and not _is_auto_alias(model_id):
            cascade.append(model_id)
    
    return cascade


def get_router_mode() -> str:
    """Получает текущий режим роутера."""
    data = load_telemetry_json()
    return data.get("router_mode", "auto")


# Загружаем модели при старте
_all_models_cache: dict[str, dict[str, Any]] | None = None
_all_models_cache_time: float = 0.0
_ALL_MODELS_CACHE_TTL = 600  # 10 минут


def get_all_models() -> dict[str, dict[str, Any]]:
    """Кешированный доступ к объединённому каталогу моделей.
    
    Объединяет:
    1. opencode.json (все провайдеры)
    2. живой список AnyModel API (если кэш свежий)
    Исключает все */auto алиасы.
    """
    global _all_models_cache, _all_models_cache_time
    now = time.time()
    if _all_models_cache is not None and now - _all_models_cache_time < _ALL_MODELS_CACHE_TTL:
        return _all_models_cache
    
    base = load_all_models_from_opencode()
    
    # Добавляем живые модели из кэша AnyModel (если уже загружен)
    if _ANYMODEL_LIVE_CACHE:
        for model_id, info in _ANYMODEL_LIVE_CACHE.items():
            if _is_auto_alias(model_id):
                continue
            if model_id not in base:
                base[model_id] = info
            else:
                # Обогащаем существующую запись данными из API
                existing = base[model_id]
                if "is_free" not in existing:
                    existing["is_free"] = info.get("is_free", False)
                if "context_length" not in existing:
                    existing["context_length"] = info.get("context_length")
    
    _all_models_cache = base
    _all_models_cache_time = now
    return _all_models_cache


def invalidate_models_cache() -> None:
    """Сбрасывает кэш каталога моделей."""
    global _all_models_cache, _all_models_cache_time
    _all_models_cache = None
    _all_models_cache_time = 0.0


# === STATE ===
@dataclass
class ProviderState:
    """Состояние провайдера/ключа."""
    banned_at: float | None = None
    ban_duration: int = KEY_BAN_DURATION
    
    def is_banned(self) -> bool:
        if self.banned_at is None:
            return False
        return time.time() - self.banned_at < self.ban_duration
    
    def ban(self) -> None:
        self.banned_at = time.time()
    
    def reset(self) -> None:
        self.banned_at = None


@dataclass
class BridgeState:
    """Глобальное состояние шлюза."""
    providers: dict[str, ProviderState] = field(default_factory=dict)
    stats: dict[str, Any] = field(default_factory=lambda: {
        "total_requests": 0,
        "cascade_fallbacks": 0,
        "context_trims": 0,
        "key_bans": 0,
    })
    
    def get_provider(self, name: str) -> ProviderState:
        if name not in self.providers:
            self.providers[name] = ProviderState()
        return self.providers[name]


state = BridgeState()


# === HELPER FUNCTIONS ===
def trim_messages(messages: list[dict]) -> list[dict]:
    """Обрезает середину messages, сохраняя system и последние N сообщений."""
    if len(messages) <= CONTEXT_KEEP_LAST + 1:
        return messages
    
    system_msgs = [m for m in messages if m.get("role") == "system"]
    non_system = [m for m in messages if m.get("role") != "system"]
    kept_non_system = non_system[-CONTEXT_KEEP_LAST:] if len(non_system) > CONTEXT_KEEP_LAST else non_system
    
    return system_msgs + kept_non_system


def get_next_model_in_cascade(current_model: str, excluded: set[str]) -> str | None:
    """Возвращает следующую модель в каскаде, исключая забаненные."""
    cascade = get_model_cascade_list()
    
    try:
        idx = cascade.index(current_model)
    except ValueError:
        idx = -1
    
    for i in range(idx + 1, len(cascade)):
        candidate = cascade[i]
        if candidate not in excluded:
            provider_state = state.get_provider(candidate)
            if not provider_state.is_banned():
                return candidate
    return None


def generate_chunk_id() -> str:
    """Генерирует ID для SSE чанка."""
    return f"chatcmpl-{uuid.uuid4().hex[:24]}"


def _safe_load_telemetry(path: Path) -> dict[str, Any]:
    """Безопасно загружает телеметрию."""
    fallback: dict[str, Any] = {"models": {}}
    try:
        if not path.exists():
            return fallback
        raw = path.read_text(encoding="utf-8")
        data = json.loads(raw)
        if not isinstance(data, dict):
            return fallback
        data.setdefault("models", {})
        return data
    except Exception:
        return fallback


def _compute_model_score(model: str, models_stats: dict[str, Any]) -> float:
    """Вычисляет числовой score для модели (0-100)."""
    stats = models_stats.get(model, {})
    
    if not stats:
        if model in RELIABLE_MODELS:
            return 65.0
        return 40.0
    
    ratings = stats.get("ratings", [])
    if ratings:
        avg_rating = sum(ratings) / len(ratings)
        base_score = avg_rating * 10
    else:
        base_score = 50.0
    
    successes = stats.get("successes", 0)
    total = stats.get("total", len(ratings) if ratings else 1)
    success_rate = (successes / total * 100) if total > 0 else 0.0
    
    if total >= 10 and success_rate < 25:
        base_score -= 55
    elif success_rate < 50:
        base_score -= 30
    elif success_rate > 90:
        base_score += 10
    
    recent_errors = stats.get("recent_errors", [])
    error_types = {e.get("type") for e in recent_errors if isinstance(e, dict)}
    if "429" in error_types or "rate_limit" in error_types:
        base_score -= 30
    if "401" in error_types or "unauthorized" in error_types:
        base_score -= 30
    if "timeout" in error_types:
        base_score -= 25
    
    latencies = [float(x) for x in stats.get("latencies_ms", []) if isinstance(x, (int, float)) and x > 0]
    if latencies:
        avg_lat = (sum(latencies) / max(1, total)) if (len(latencies) == 1 and total > 1) else (sum(latencies) / len(latencies))
        if avg_lat < 1500:
            base_score += 8
        elif avg_lat > 8000:
            base_score -= 15
        elif avg_lat > 5000:
            base_score -= 8

    if model in RELIABLE_MODELS:
        base_score += 5
    
    return max(0.0, min(100.0, base_score))


def rank_models_by_monster_rating(
    candidates: list[str],
    telemetry_path: Path | None = None,
) -> list[str]:
    """Сортирует модели по рейтингу Монстра (1-10★) и метрикам надёжности."""
    if telemetry_path is not None:
        models_stats = _safe_load_telemetry(telemetry_path).get("models", {})
    else:
        merged = merge_all_telemetry()
        models_stats = merged.get("models", {})
    
    scored: list[tuple[str, float]] = []
    
    for model in candidates:
        if _is_auto_alias(model):
            continue
        score = _compute_model_score(model, models_stats)
        scored.append((model, score))
    
    scored.sort(key=lambda x: x[1], reverse=True)
    
    return [model for model, _ in scored]


# === STREAMING ===
async def stream_openai_sse(
    response: web.StreamResponse,
    upstream_resp: Any,
    model: str,
) -> None:
    if isinstance(upstream_resp, bytes):
        for line in upstream_resp.decode('utf-8', errors='replace').splitlines():
            if line.startswith('data: '):
                await response.write((line + chr(10) + chr(10)).encode('utf-8'))
        if b'[DONE]' not in upstream_resp:
            await response.write(('data: [DONE]' + chr(10) + chr(10)).encode('utf-8'))
        return
    """Транслирует SSE поток в формате OpenAI."""
    chunk_id = generate_chunk_id()
    if isinstance(upstream_resp, dict):
        choice = (upstream_resp.get("choices") or [{}])[0]
        msg = choice.get("message") or {"role": "assistant", "content": ""}
        chunk_payload = {
            "id": upstream_resp.get("id", chunk_id),
            "object": "chat.completion.chunk",
            "created": upstream_resp.get("created", int(time.time())),
            "model": model,
            "choices": [{"index": 0, "delta": msg, "finish_reason": choice.get("finish_reason") or "stop"}],
        }
        await response.write(("data: " + json.dumps(chunk_payload, ensure_ascii=False) + chr(10) + chr(10)).encode("utf-8"))
        await response.write(("data: [DONE]" + chr(10) + chr(10)).encode("utf-8"))
        return
    buffer = b""
    
    async for chunk in upstream_resp.content:
        buffer += chunk
        
        while b"\n\n" in buffer:
            event, buffer = buffer.split(b"\n\n", 1)
            event_text = event.decode("utf-8", errors="replace")
            
            if not event_text.strip():
                continue
            
            for line in event_text.split("\n"):
                if line.startswith("data: "):
                    data_str = line[6:]
                    
                    if data_str == "[DONE]":
                        await response.write(b"data: [DONE]\n\n")
                        return
                    
                    try:
                        data = json.loads(data_str)
                        
                        normalized = {
                            "id": data.get("id", chunk_id),
                            "object": "chat.completion.chunk",
                            "created": data.get("created", int(time.time())),
                            "model": data.get("model", model),
                            "choices": data.get("choices", []),
                        }
                        
                        sse_data = f"data: {json.dumps(normalized)}\n\n"
                        await response.write(sse_data.encode("utf-8"))
                        
                    except json.JSONDecodeError:
                        await response.write(f"data: {data_str}\n\n".encode("utf-8"))


# === HTML DASHBOARD ===
INDEX_HTML = """<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<title>Monster Lab • Local Bridge Dashboard</title>
<style>
body{font-family:system-ui;margin:2rem;background:#0b0f14;color:#e6edf3}
h1{margin:0 0 1rem;font-size:1.8rem}
.card{background:#161b22;border:1px solid #30363d;border-radius:8px;padding:1rem;margin-bottom:1rem}
table{width:100%;border-collapse:collapse}
th,td{padding:.5rem;text-align:left;border-bottom:1px solid #30363d}
.status{display:inline-block;padding:.2rem .6rem;border-radius:999px;font-size:.8rem}
.online{background:#238636;color:#fff}.offline{background:#da3633;color:#fff}
.banned{background:#6e7681;color:#fff}
button{background:#238636;color:#fff;border:none;padding:.4rem .8rem;border-radius:4px;cursor:pointer;margin-right:.4rem}
button.active{background:#1f6feb}
code{background:#30363d;padding:.1rem .3rem;border-radius:3px;font-size:.9rem}
.model-tag{font-size:0.75rem;padding:0.15rem 0.4rem;border-radius:3px;background:#30363d;margin-left:0.3rem}
.search-box{width:calc(100% - 1rem);padding:0.5rem;margin-bottom:.5rem;background:#0d1116;border:1px solid #30363d;color:#e6edf3;border-radius:4px}
.rating-9{color:#3fb950}.rating-8{color:#a5d6ff}.rating-7{color:#ffa657}.rating-low{color:#f85149}
.free-badge{font-size:.7rem;padding:.1rem .3rem;border-radius:3px;background:#1f6feb;color:#fff;margin-left:.3rem}
.paid-badge{font-size:.7rem;padding:.1rem .3rem;border-radius:3px;background:#8957e5;color:#fff;margin-left:.3rem}
.filters{display:flex;gap:.5rem;margin-bottom:.75rem;flex-wrap:wrap}
</style>
</head>
<body>
<h1>🧠 Local Bridge — Dashboard</h1>
<div class="card">
  <div style="display:flex;gap:1rem;align-items:center;margin-bottom:1rem">
    <div>Статус: <b id="status" class="status online">Активен</b></div>
    <div>Режим роутера: <b id="router_mode">auto</b></div>
    <button onclick="refresh()">↻ Обновить</button>
  </div>
  <div id="stats"></div>
</div>
<div class="card">
  <h3>📊 Статистика</h3>
  <div id="metrics"></div>
</div>
<div class="card">
  <h3>🤖 Каталог моделей <span id="model_count" class="model-tag">0</span></h3>
  <input type="text" class="search-box" id="model_search" placeholder="Поиск модели..." oninput="filterModels()">
  <div class="filters">
    <button id="filter_all" class="active" onclick="setFilter('all')">Все</button>
    <button id="filter_free" onclick="setFilter('free')">🆓 Бесплатные</button>
    <button id="filter_paid" onclick="setFilter('paid')">💰 Платные AnyModel</button>
  </div>
  <div id="models"></div>
</div>
<div class="card">
  <h3>📜 История запросов <span id="request_count" class="model-tag">0</span></h3>
  <div id="requests"></div>
</div>
<div class="card">
  <h3>🔑 Провайдеры</h3>
  <div id="providers"></div>
</div>
<script>
let allModels = {};
let currentFilter = 'all';
let timer = null;

async function refresh() {
  try {
    const r = await fetch('/api/stats');
    const data = await r.json();
    document.getElementById('status').textContent = 'Активен';
    document.getElementById('status').className = 'status online';
    document.getElementById('router_mode').textContent = data.router_mode || 'auto';
    renderStats(data);
    renderProviders(data.providers || {});
    allModels = data.all_models || {};
    applyFilter();
    renderRequests(data.recent_requests || []);
  } catch (e) {
    document.getElementById('status').textContent = 'Ошибка';
    document.getElementById('status').className = 'status offline';
  }
}

function setFilter(f) {
  currentFilter = f;
  document.querySelectorAll('.filters button').forEach(b => b.classList.remove('active'));
  document.getElementById('filter_' + f).classList.add('active');
  applyFilter();
}

function applyFilter() {
  const search = (document.getElementById('model_search').value || '').toLowerCase();
  const filtered = {};
  for (const [id, info] of Object.entries(allModels)) {
    // Текстовый фильтр
    if (search && !id.toLowerCase().includes(search) && !(info.name || '').toLowerCase().includes(search)) continue;
    // Фильтр по типу
    if (currentFilter === 'free' && !info.is_free) continue;
    if (currentFilter === 'paid' && (info.provider !== 'anymodel' || info.is_free)) continue;
    filtered[id] = info;
  }
  renderModels(filtered);
}

function renderStats(data) {
  const el = document.getElementById('metrics');
  el.innerHTML = `
    <table>
      <tr><td>Всего запросов</td><td><code>${data.total_requests ?? 0}</code></td></tr>
      <tr><td>Каскадных фолбэков</td><td><code>${data.cascade_fallbacks ?? 0}</code></td></tr>
      <tr><td>Обрезок контекста</td><td><code>${data.context_trims ?? 0}</code></td></tr>
      <tr><td>Заблокированных ключей</td><td><code>${data.key_bans ?? 0}</code></td></tr>
    </table>
  `;
}

function filterModels() { applyFilter(); }

function renderModels(models) {
  const el = document.getElementById('models');
  const countEl = document.getElementById('model_count');

  // Сортируем: сначала по avg_rating desc, затем по total_requests desc
  const entries = Object.entries(models).sort((a, b) => {
    const ra = a[1].avg_rating || 0;
    const rb = b[1].avg_rating || 0;
    if (rb !== ra) return rb - ra;
    return (b[1].total_requests || 0) - (a[1].total_requests || 0);
  });

  countEl.textContent = entries.length;
  
  if (!entries.length) {
    el.innerHTML = '<i>Нет моделей</i>';
    return;
  }
  
  let html = '<table><tr><th>#</th><th>Провайдер</th><th>Модель</th><th>★ Рейтинг</th><th>Успех %</th><th>Запросов</th></tr>';
  
  entries.forEach(([id, info], idx) => {
    const rating = info.avg_rating;
    const ratingClass = rating >= 9 ? 'rating-9' : rating >= 8 ? 'rating-8' : rating >= 7 ? 'rating-7' : rating ? 'rating-low' : '';
    const freeBadge = info.is_free ? '<span class="free-badge">FREE</span>' : (info.provider === 'anymodel' ? '<span class="paid-badge">PAID</span>' : '');
    html += `<tr>
      <td style="color:#8b949e">${idx + 1}</td>
      <td><code>${info.provider_display || info.provider || '—'}</code></td>
      <td><code>${id}</code>${freeBadge}<br><small style="color:#8b949e">${info.name || ''}</small></td>
      <td class="${ratingClass}">${rating ? rating.toFixed(1) + '★' : '—'}</td>
      <td>${info.success_rate != null ? info.success_rate.toFixed(1) + '%' : '—'}</td>
      <td>${info.total_requests || 0}</td>
    </tr>`;
  });
  html += '</table>';
  el.innerHTML = html;
}

function renderRequests(requests) {
  const el = document.getElementById('requests');
  const countEl = document.getElementById('request_count');
  countEl.textContent = requests.length;
  
  if (!requests.length) {
    el.innerHTML = '<i>Нет запросов</i>';
    return;
  }
  
  let html = '<table><tr><th>Время</th><th>Модель</th><th>Статус</th><th>Задержка</th><th>Стоимость</th><th>★</th></tr>';
  
  for (const r of requests.slice(0, 50)) {
    const statusClass = r.status === 'success' ? 'online' : 'offline';
    html += `<tr>
      <td><small>${r.ts || '—'}</small></td>
      <td><code>${r.model || '—'}</code></td>
      <td><span class="status ${statusClass}">${r.status || '—'}</span></td>
      <td>${r.latency_ms ? r.latency_ms + 'ms' : '—'}</td>
      <td>${r.cost_usd ? '$' + r.cost_usd.toFixed(4) : '—'}</td>
      <td>${r.rating ? r.rating + '★' : '—'}</td>
    </tr>`;
  }
  html += '</table>';
  el.innerHTML = html;
}

function renderProviders(providers) {
  const el = document.getElementById('providers');
  if (!Object.keys(providers).length) {
    el.innerHTML = '<i>Нет данных о провайдерах</i>';
    return;
  }
  let html = '<table><tr><th>Модель</th><th>Статус</th></tr>';
  for (const [name, p] of Object.entries(providers)) {
    const isBanned = p.banned ?? false;
    html += `<tr>
      <td><code>${name}</code></td>
      <td><span class="status ${isBanned ? 'banned' : 'online'}">${isBanned ? 'Заблокирован' : 'Активен'}</span></td>
    </tr>`;
  }
  html += '</table>';
  el.innerHTML = html;
}

function startAuto() {
  if (timer) clearInterval(timer);
  timer = setInterval(refresh, 5000);
}

refresh();
startAuto();
</script>
</body>
</html>
"""


# === HTTP HANDLERS ===
async def handle_ui(request: web.Request) -> web.Response:
    """Отдаёт HTML дашборд на GET /ui."""
    return web.Response(
        text=INDEX_HTML,
        content_type="text/html",
        charset="utf-8",
        status=200,
    )



def _offline_ids_catalog() -> dict:
    res = {}
    for cand in [Path(__file__).resolve().parent / "anymodel_ids.txt", Path("02_MONSTER_LAB/anymodel_ids.txt"), Path("projects/private_project/02_MONSTER_LAB/anymodel_ids.txt")]:
        if cand.exists():
            for line in cand.read_text(encoding="utf-8-sig").splitlines():
                mid = line.strip()
                if mid and "monster" not in mid.lower() and not mid.lower().endswith("/auto"):
                    res[mid] = {"name": mid, "provider": mid.split("/")[0] if "/" in mid else "AnyModel"}
    return res

async def handle_stats(request: web.Request) -> web.Response:
    """Возвращает полную статистику шлюза с историей запросов."""
    providers_status = {}
    for name, prov in state.providers.items():
        providers_status[name] = {
            "banned": prov.is_banned(),
            "banned_at": prov.banned_at,
        }
    
    router_mode = get_router_mode()
    
    # Инициируем фоновое обновление кэша живых моделей (не блокируем ответ)
    asyncio.ensure_future(_fetch_anymodel_live_models_async()).add_done_callback(
        lambda fut: invalidate_models_cache() if not fut.exception() and fut.result() else None
    )
    
    # Получаем все модели с метриками
    all_models = {**_offline_ids_catalog(), **get_all_models()}
    merged_telemetry = merge_all_telemetry()
    model_stats = merged_telemetry.get("models", {})
    
    # Обогащаем модели статистикой, исключаем auto-алиасы
    models_with_stats: dict[str, Any] = {}
    for model_id, model_info in all_models.items():
        if _is_auto_alias(model_id):
            continue
        stats = model_stats.get(model_id, {})
        total = stats.get("total", 0)
        successes = stats.get("successes", 0)
        ratings = stats.get("ratings", [])
        latencies = stats.get("latencies_ms", [])
        costs = stats.get("costs_usd", [])
        
        models_with_stats[model_id] = {
            **model_info,
            "total_requests": total,
            "success_rate": (successes / total * 100) if total > 0 else None,
            "avg_rating": (sum(ratings) / len(ratings)) if ratings else None,
            "avg_latency_ms": (sum(latencies) / len(latencies)) if latencies else None,
            "total_cost_usd": sum(costs) if costs else 0,
        }
    
    # Последние запросы
    recent_requests = merged_telemetry.get("requests", [])
    
    return web.json_response({
        "status": "active",
        "router_mode": router_mode,
        "total_requests": state.stats["total_requests"],
        "cascade_fallbacks": state.stats["cascade_fallbacks"],
        "context_trims": state.stats["context_trims"],
        "key_bans": state.stats["key_bans"],
        "providers": providers_status,
        "model_cascade": [m for m in get_model_cascade_list() if not _is_auto_alias(m)],
        "all_models": models_with_stats,
        "recent_requests": recent_requests,
    })


async def handle_telemetry(request: web.Request) -> web.Response:
    """Алиас для /api/stats (совместимость с dashboard.py)."""
    return await handle_stats(request)


async def handle_health(request: web.Request) -> web.Response:
    """Health check endpoint."""
    return web.json_response({"status": "ok", "port": BRIDGE_PORT})


async def proxy_chat_completion(
    session: ClientSession,
    messages: list[dict],
    model: str,
    api_key: str,
    stream: bool = False,
    **extra: Any,
) -> tuple[Any, str | None]:
    """Проксирует запрос к AnyModel API."""
    url = f"{ANYMODEL_BASE_URL}/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": messages,
        "stream": stream,
        **extra,
    }
    
    start_time = time.time()
    
    try:
        async with session.post(url, json=payload, headers=headers) as resp:
            latency_ms = int((time.time() - start_time) * 1000)
            
            if resp.status == 200:
                if stream:
                    try:
                        raw = await resp.read()
                    except Exception:
                        return None, "RATE_LIMIT"
                    save_request_to_db(model=model, status='success', latency_ms=latency_ms)
                    return raw, None
                else:
                    data = await resp.json()
                    usage = data.get("usage", {})
                    save_request_to_db(
                        model=model,
                        status="success",
                        latency_ms=latency_ms,
                        input_tokens=usage.get("prompt_tokens"),
                        output_tokens=usage.get("completion_tokens"),
                    )
                    return data, None
            
            if resp.status in (400, 404, 429, 502, 503):
                save_request_to_db(model=model, status="error", latency_ms=latency_ms, error_type="rate_limit")
                return None, "RATE_LIMIT"
            
            if resp.status == 413:
                save_request_to_db(model=model, status="error", latency_ms=latency_ms, error_type="context_too_large")
                return None, "CONTEXT_TOO_LARGE"
            
            if resp.status == 401:
                save_request_to_db(model=model, status="error", latency_ms=latency_ms, error_type="unauthorized")
                return None, "UNAUTHORIZED"
            
            try:
                error_data = await resp.json()
            except Exception:
                error_data = {"error": await resp.text()}
            save_request_to_db(model=model, status="error", latency_ms=latency_ms, error_type=f"http_{resp.status}")
            return {"error": error_data, "status": resp.status}, "OTHER_ERROR"
    
    except ClientResponseError as e:
        latency_ms = int((time.time() - start_time) * 1000)
        if e.status in (400, 404, 429, 502, 503):
            save_request_to_db(model=model, status="error", latency_ms=latency_ms, error_type="rate_limit")
            return None, "RATE_LIMIT"
        if e.status == 413:
            save_request_to_db(model=model, status="error", latency_ms=latency_ms, error_type="context_too_large")
            return None, "CONTEXT_TOO_LARGE"
        if e.status == 401:
            save_request_to_db(model=model, status="error", latency_ms=latency_ms, error_type="unauthorized")
            return None, "UNAUTHORIZED"
        save_request_to_db(model=model, status="error", latency_ms=latency_ms, error_type=f"http_{e.status}")
        return {"error": str(e)}, "OTHER_ERROR"
    except Exception as e:
        latency_ms = int((time.time() - start_time) * 1000)
        save_request_to_db(model=model, status="error", latency_ms=latency_ms, error_type="exception")
        return {"error": str(e)}, "OTHER_ERROR"


def _get_next_ranked_model(ranked_models: list[str], tried: set[str]) -> str | None:
    """Возвращает следующую модель из отсортированного списка, исключая tried."""
    for model in ranked_models:
        if model not in tried:
            provider = state.get_provider(model)
            if not provider.is_banned():
                return model
    return None



def _read_opencode_key() -> str:
    try:
        for cand in [Path(__file__).resolve().parents[3] / "opencode.json", Path("opencode.json")]:
            if cand.exists():
                d = json.loads(cand.read_text(encoding="utf-8"))
                return d.get("provider", {}).get("anymodel", {}).get("options", {}).get("apiKey", "")
    except Exception:
        pass
    return ""
async def handle_chat_completions(request: web.Request) -> web.Response:
    """Main endpoint: /v1/chat/completions с каскадным фолбэком по рейтингу Монстра."""
    global state
    
    try:
        body = await request.json()
    except json.JSONDecodeError:
        return web.json_response({"error": "Invalid JSON"}, status=400)
    
    messages = body.get("messages", [])
    requested_model = body.get("model", get_model_cascade_list()[0])
    stream = body.get("stream", False)
    extra = {k: v for k, v in body.items() if k not in ("messages", "model", "stream")}
    
    api_key = request.headers.get("Authorization", "").replace("Bearer ", "").strip()
    if not api_key or api_key == "monster-local" or not api_key.startswith("sk-"):
        api_key = os.environ.get("ANYMODEL_API_KEY") or _read_opencode_key()
    if not api_key:
        api_key = os.environ.get("ANYMODEL_API_KEY", "")
    
    if not api_key:
        return web.json_response({"error": "No API key provided"}, status=401)
    
    state.stats["total_requests"] += 1
    
    # Динамическая сортировка моделей по рейтингу + Светофор 80/20 (СЭР ВИЖН v2.0)
    cascade = [m for m in get_model_cascade_list() if not _is_auto_alias(m)]
    ranked_models = rank_models_by_monster_rating(cascade)
    task_tier = detect_task_tier(messages, request.headers)
    if _is_auto_alias(requested_model):
        ranked_models = apply_tier_priority(ranked_models, task_tier)
    
    if requested_model not in ranked_models and not _is_auto_alias(requested_model):
        ranked_models = [requested_model] + ranked_models
    elif requested_model in ranked_models:
        provider = state.get_provider(requested_model)
        if not provider.is_banned():
            ranked_models.remove(requested_model)
            ranked_models = [requested_model] + ranked_models
    
    current_model = ranked_models[0] if ranked_models else get_model_cascade_list()[0]
    tried_models: set[str] = set()
    current_messages = messages.copy()
    trim_attempted = False
    
    async with ClientSession() as session:
        while True:
            provider = state.get_provider(current_model)
            if provider.is_banned() and current_model not in tried_models:
                tried_models.add(current_model)
                next_model = _get_next_ranked_model(ranked_models, tried_models)
                if next_model:
                    current_model = next_model
                    continue
                else:
                    return web.json_response(
                        {"error": "All providers are temporarily unavailable"},
                        status=503,
                    )
            
            tried_models.add(current_model)
            
            result, error = await proxy_chat_completion(
                session,
                current_messages,
                current_model,
                api_key,
                stream,
                **extra,
            )
            
            if error is None:
                if stream:
                    response = web.StreamResponse(status=200)
                    response.content_type = "text/event-stream"
                    response.headers["Cache-Control"] = "no-cache"
                    response.headers["Connection"] = "keep-alive"
                    response.headers["X-Accel-Buffering"] = "no"
                    await response.prepare(request)
                    
                    await stream_openai_sse(response, result, current_model)
                    return response
                else:
                    return web.json_response(result)
            
            if error == "RATE_LIMIT":
                state.stats["cascade_fallbacks"] += 1
                next_model = _get_next_ranked_model(ranked_models, tried_models)
                if next_model:
                    current_model = next_model
                    continue
                else:
                    return web.json_response(
                        {"error": "All pools busy", "tried_models": list(tried_models)},
                        status=503,
                    )
            
            if error == "CONTEXT_TOO_LARGE":
                if trim_attempted:
                    return web.json_response(
                        {"error": "Context still too large after trimming"},
                        status=413,
                    )
                
                state.stats["context_trims"] += 1
                current_messages = trim_messages(current_messages)
                trim_attempted = True
                tried_models.discard(current_model)
                continue
            
            if error == "UNAUTHORIZED":
                state.stats["key_bans"] += 1
                provider.ban()
                
                next_model = _get_next_ranked_model(ranked_models, tried_models)
                if next_model:
                    current_model = next_model
                    continue
                else:
                    return web.json_response(
                        {"error": "All API keys are invalid or banned"},
                        status=401,
                    )
            
            status = result.get("status", 500) if isinstance(result, dict) else 500
            return web.json_response(result, status=status)
    
    return web.json_response({"error": "Unexpected state"}, status=500)


def create_app() -> web.Application:
    """Создаёт aiohttp приложение."""
    app = web.Application()
    
    app.router.add_post("/v1/chat/completions", handle_chat_completions)
    app.router.add_post("/chat/completions", handle_chat_completions)
    app.router.add_get("/health", handle_health)
    
    app.router.add_get("/ui", handle_ui)
    app.router.add_get("/api/stats", handle_stats)
    app.router.add_get("/api/telemetry", handle_telemetry)
    
    return app


def run_server(port: int = BRIDGE_PORT) -> None:
    """Запускает сервер."""
    app = create_app()
    web.run_app(app, host="127.0.0.1", port=port, print=lambda x: None)


def is_port_in_use(port: int) -> bool:
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(("127.0.0.1", port)) == 0

if __name__ == "__main__":
    if is_port_in_use(BRIDGE_PORT):
        print(f"Monster bridge (port {BRIDGE_PORT}) is already running. Single-Instance lock active, exiting cleanly.")
        sys.exit(0)
    run_server()
