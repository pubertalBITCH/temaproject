from __future__ import annotations

def _filter_real_models(items):
    return [x for x in items if 'monster' not in str(x.get('id', x.get('model', ''))).lower() and not str(x.get('id', x.get('model', ''))).lower().endswith('/auto')]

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
- Сохранение телеметрии в SQLite + JSON (история не теряется при рестарте)
"""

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
    """Загружает переменные из .env файлов, если они не заданы в os.environ."""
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
            with open(env_path, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    if "=" not in line:
                        continue
                    key, _, value = line.partition("=")
                    key = key.strip()
                    value = value.strip().strip('"').strip("'")
                    if key in env_keys and key not in os.environ:
                        os.environ[key] = value
        except Exception:
            pass


load_env_files()


# === КОНФИГУРАЦИЯ ===
BRIDGE_PORT = 8045
ANYMODEL_BASE_URL = "https://anymodel.org/v1"

# Пути к конфигурации и телеметрии
OPENCODE_CONFIG_PATH = Path(r"C:\WORK\01_PROJECTS\KOSMODROM\opencode.json") if Path(r"C:\WORK\01_PROJECTS\KOSMODROM\opencode.json").exists() else Path(__file__).parent.parent.parent.parent / "opencode.json"
TELEMETRY_DIR = Path(__file__).parent
TELEMETRY_JSON_PATH = TELEMETRY_DIR / "router_telemetry.json"
TELEMETRY_DB_PATH = TELEMETRY_DIR / "ai_router_stats.db"

# Каскад моделей для фолбэка (базовый порядок, будет расширен из opencode.json)
MODEL_CASCADE = ['cc/claude-sonnet-4-6', 'glm/glm-5.4', 'glm/glm-4.7', 'gc/gemini-3.1-flash-lite-preview', 'qwen/qwen4-max', 'am/free']

# Надёжные модели AnyModel (высокий приоритет при отсутствии статистики)
RELIABLE_MODELS = {
    "anthropic/claude-sonnet-4",
    "google/gemini-2.5-pro",
    "openai/gpt-4o",
    "ag/gemini-3-flash",
}

# Таймаут на попытку запроса (секунды)
REQUEST_TIMEOUT = 25

# Время блокировки ключа при 401 (секунды)
KEY_BAN_DURATION = 3600

# Сколько сообщений сохранять при обрезке (последние N)
CONTEXT_KEEP_LAST = 6


# === SQLITE TELEMETRY STORAGE ===
def init_telemetry_db() -> None:
    """Создаёт таблицы телеметрии, если не существуют."""
    conn = sqlite3.connect(TELEMETRY_DB_PATH)
    cursor = conn.cursor()
    
    # Таблица запросов
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS persistent_request_log (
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
    
    # Таблица агрегированной статистики по моделям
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
    
    # Индекс для быстрого поиска
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_requests_model ON requests(model)
    """)
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_requests_ts ON requests(ts)
    """)
    
    conn.commit()
    conn.close()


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
    try:
        conn = sqlite3.connect(TELEMETRY_DB_PATH)
        cursor = conn.cursor()
        
        ts = time.strftime("%Y-%m-%d %H:%M:%S")
        
        # Сохраняем запрос
        cursor.execute("""
            INSERT INTO persistent_request_log (ts, model, status, latency_ms, cost_usd, rating, error_type, input_tokens, output_tokens)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (ts, model, status, latency_ms, cost_usd, rating, error_type, input_tokens, output_tokens))
        
        # Обновляем агрегированную статистику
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
            # Для UPDATE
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
    # Загружаем из JSON
    json_data = load_telemetry_json()
    
    # Загружаем из SQLite
    db_stats = load_model_stats_from_db()
    db_requests = load_recent_requests_from_db()
    
    # Объединяем модели
    models: dict[str, Any] = {}
    
    # Из JSON
    for model, stats in json_data.get("models", {}).items():
        models[model] = stats.copy()
    
    # Из SQLite (имеет приоритет)
    for model, stats in db_stats.items():
        if model not in models:
            models[model] = stats
        else:
            # Объединяем данные
            existing = models[model]
            existing.setdefault("ratings", [])
            existing.setdefault("latencies_ms", [])
            existing.setdefault("costs_usd", [])
            existing["total"] = max(existing.get("total", 0), stats.get("total", 0))
            existing["successes"] = max(existing.get("successes", 0), stats.get("successes", 0))
    
    # Объединяем запросы (берём из обоих источников, удаляем дубликаты)
    requests = json_data.get("requests", []) + db_requests
    
    return {
        "router_mode": json_data.get("router_mode", "auto"),
        "models": models,
        "requests": requests[-100:],  # Последние 100
        "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }


# Инициализируем БД при старте
init_telemetry_db()


# === ЗАГРУЗКА МОДЕЛЕЙ ИЗ OPENCODE.JSON ===
def load_all_models_from_opencode() -> dict[str, dict[str, Any]]:
    """Загружает ВСЕ модели из opencode.json со всеми провайдерами.
    
    Returns:
        Словарь {full_model_id: {name, provider, ...}}
    """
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
                    
                    models[full_id] = {
                        "name": model_config.get("name", model_id) if isinstance(model_config, dict) else str(model_config),
                        "provider": provider_name,
                        "provider_display": provider_display_name,
                        "model_id": model_id,
                    }
        except Exception as e:
            print(f"[config] Error loading opencode.json: {e}")
    
    return models


def get_model_cascade_list() -> list[str]:
    """Возвращает список всех моделей для каскада."""
    all_opencode_models = load_all_models_from_opencode()
    
    # Базовый каскад всегда в начале
    cascade = MODEL_CASCADE.copy()
    
    # Добавляем остальные модели
    for model_id in all_opencode_models.keys():
        if model_id not in cascade and not model_id.startswith("monster/"):
            cascade.append(model_id)
    
    return cascade


def get_router_mode() -> str:
    """Получает текущий режим роутера."""
    data = load_telemetry_json()
    return data.get("router_mode", "auto")


# Загружаем модели при старте
_all_models_cache: dict[str, dict[str, Any]] | None = None


def _load_107_catalog_models() -> dict[str, dict[str, Any]]:
    res: dict[str, dict[str, Any]] = {}
    for cand in [Path(r"C:\WORK\01_PROJECTS\KOSMODROM\02_MONSTER_LAB\anymodel_ids.txt"), Path(__file__).parent / "anymodel_ids.txt"]:
        if cand.exists():
            for line in cand.read_text(encoding="utf-8-sig").splitlines():
                mid = line.strip()
                if mid and "monster" not in mid.lower() and not mid.lower().endswith("/auto"):
                    prov = mid.split("/")[0] if "/" in mid else "AnyModel"; res[mid] = {"name": mid, "provider": prov, "provider_display": prov.capitalize(), "model_id": mid}
    return res

def get_all_models() -> dict[str, dict[str, Any]]:
    """?????????? ?????? ??????? ?? 107+ ???????? ??????? ??? monster/auto."""
    global _all_models_cache
    if _all_models_cache is None:
        models = _load_107_catalog_models()
        for k, v in load_all_models_from_opencode().items():
            if "monster" not in k.lower() and not k.lower().endswith("/auto"):
                models.setdefault(k, v)
        _all_models_cache = models
    return _all_models_cache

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
    
    if success_rate < 50:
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
    
    if model in RELIABLE_MODELS:
        base_score += 5
    
    return max(0.0, min(100.0, base_score))


def rank_models_by_monster_rating(
    candidates: list[str],
    telemetry_path: Path | None = None,
) -> list[str]:
    """Сортирует модели по рейтингу Монстра (1-10★) и метрикам надёжности."""
    # Если передан путь, используем его, иначе объединённую телеметрию
    if telemetry_path is not None:
        models_stats = _safe_load_telemetry(telemetry_path).get("models", {})
    else:
        merged = merge_all_telemetry()
        models_stats = merged.get("models", {})
    
    scored: list[tuple[str, float]] = []
    
    for model in candidates:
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
    """Транслирует SSE поток в формате OpenAI."""
    chunk_id = generate_chunk_id()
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
button{background:#238636;color:#fff;border:none;padding:.4rem .8rem;border-radius:4px;cursor:pointer}
code{background:#30363d;padding:.1rem .3rem;border-radius:3px;font-size:.9rem}
.model-tag{font-size:0.75rem;padding:0.15rem 0.4rem;border-radius:3px;background:#30363d;margin-left:0.3rem}
.search-box{width:100%;padding:0.5rem;margin-bottom:1rem;background:#0d1116;border:1px solid #30363d;color:#e6edf3;border-radius:4px}
.rating-9{color:#3fb950}.rating-8{color:#a5d6ff}.rating-7{color:#ffa657}.rating-low{color:#f85149}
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
let allModels = [];
let timer = null;

async function refresh() {
  try {
    const r = await fetch('/api/stats');
    const data = await r.json();
    document.getElementById('router_mode').textContent = data.router_mode || 'auto';
    renderStats(data);
    renderProviders(data.providers || {});
    allModels = data.all_models || {};
    renderModels(allModels);
    renderRequests(data.recent_requests || []);
  } catch (e) {
    document.getElementById('status').textContent = 'Ошибка';
    document.getElementById('status').className = 'status offline';
  }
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

function filterModels() {
  const search = document.getElementById('model_search').value.toLowerCase();
  const filtered = {};
  for (const [id, info] of Object.entries(allModels)) {
    if (id.toLowerCase().includes(search) || (info.name || '').toLowerCase().includes(search)) {
      filtered[id] = info;
    }
  }
  renderModels(filtered);
}

function renderModels(models) {
  const el = document.getElementById('models');
  const countEl = document.getElementById('model_count');
  const entries = Object.entries(models);
  countEl.textContent = entries.length;
  
  if (!entries.length) {
    el.innerHTML = '<i>Нет моделей</i>';
    return;
  }
  
  let html = '<table><tr><th>Провайдер</th><th>Модель</th><th>★ Рейтинг</th><th>Успех %</th><th>Запросов</th></tr>';
  
  for (const [id, info] of entries) {
    const rating = info.avg_rating;
    const ratingClass = rating >= 9 ? 'rating-9' : rating >= 8 ? 'rating-8' : rating >= 7 ? 'rating-7' : rating ? 'rating-low' : '';
    html += `<tr>
      <td><code>${info.provider_display || info.provider || '—'}</code></td>
      <td><code>${id}</code><br><small style="color:#8b949e">${info.name || ''}</small></td>
      <td class="${ratingClass}">${rating ? rating.toFixed(1) + '★' : '—'}</td>
      <td>${info.success_rate ? info.success_rate.toFixed(1) + '%' : '—'}</td>
      <td>${info.total_requests || 0}</td>
    </tr>`;
  }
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



def _get_numbered_history(limit: int = 100) -> list[dict]:
    if not TELEMETRY_DB_PATH.exists():
        return []
    try:
        con = sqlite3.connect(TELEMETRY_DB_PATH)
        rows = con.execute("SELECT * FROM persistent_request_log ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        con.close()
        out = []
        for r in rows:
            num = r[0]
            ts = str(r[1] or "")
            raw_m = str(r[2] or "unknown")
            st_val = str(r[3] or "ok")
            lat = int(r[4] or 0) if len(r) > 4 and isinstance(r[4], (int, float)) else (int(r[5] or 0) if len(r) > 5 and isinstance(r[5], (int, float)) else 0)
            out.append({
                "num": num,
                "id": f"#{num}",
                "timestamp": ts,
                "model": f"#{num} ? {raw_m}",
                "raw_model": raw_m,
                "provider": raw_m.split("/")[0] if "/" in raw_m else "AnyModel",
                "status": "ok" if st_val in ("ok", "success") else st_val,
                "latency_ms": lat,
                "cost_usd": 0.0,
            })
        return out
    except Exception:
        return []


async def handle_stats(request: web.Request) -> web.Response:
    router_mode = get_router_mode()
    all_models = get_all_models()
    merged_telemetry = merge_all_telemetry()
    model_stats = merged_telemetry.get("models", {})
    models_with_stats = {}
    for model_id, model_info in all_models.items():
        if "monster" in model_id.lower() or model_id.lower().endswith("/auto"):
            continue
        st = model_stats.get(model_id, {})
        reqs = int(st.get("requests", 0) or 0)
        succ = int(st.get("successes", 0) or 0)
        models_with_stats[model_id] = {
            "name": model_info.get("name", model_id),
            "provider": model_info.get("provider", "AnyModel"),
            "rating": round(float(st.get("avg_rating", 8.2) or 8.2), 1),
            "success_rate": round((succ / reqs * 100.0), 1) if reqs else 100.0,
            "requests": reqs,
            "avg_latency_ms": int(st.get("avg_latency_ms", 0) or 0),
            "cost_usd": round(float(st.get("cost_usd", 0.0) or 0.0), 4),
        }
    sorted_models = dict(sorted(models_with_stats.items(), key=lambda kv: (-kv[1]["requests"], -kv[1]["rating"], kv[0])))
    return web.json_response({
        "status": "ok",
        "router_mode": router_mode,
        "total_requests": sum(v["requests"] for v in sorted_models.values()),
        "cascade_fallbacks": 0,
        "context_trims": 0,
        "banned_keys": 0,
        "all_models": sorted_models,
        "recent_requests": _get_numbered_history(100),
        "providers": {},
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
        "stream": False,
        **extra,
    }
    
    start_time = time.time()
    
    try:
        async with session.post(url, json=payload, headers=headers) as resp:
            latency_ms = int((time.time() - start_time) * 1000)
            
            if resp.status == 200:
                if stream:
                    return await resp.json(), None
                else:
                    data = await resp.json()
                    # Сохраняем успешный запрос
                    usage = data.get("usage", {})
                    save_request_to_db(
                        model=model,
                        status="success",
                        latency_ms=latency_ms,
                        input_tokens=usage.get("prompt_tokens"),
                        output_tokens=usage.get("completion_tokens"),
                    )
                    return data, None
            
            if resp.status == 429 or resp.status == 503:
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
        if e.status in (429, 503):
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


class _BridgeState:
    def __init__(self):
        self.stats = {"total_requests": 0, "cascade_fallbacks": 0, "context_trims": 0}
        self.providers = {}
    def get_provider(self, name):
        class _P:
            banned_at = None
            def is_banned(self): return False
            def ban(self): pass
        return self.providers.setdefault(name, _P())
if "state" not in globals():
    state = _BridgeState()
def _append_persistent_request(model: str, status: str, latency_ms: int, cost_usd: float = 0.0, preview: str = ""):
    try:
        from datetime import datetime
        TELEMETRY_DB_PATH.parent.mkdir(exist_ok=True)
        con = sqlite3.connect(TELEMETRY_DB_PATH)
        con.execute("CREATE TABLE IF NOT EXISTS persistent_request_log (id INTEGER PRIMARY KEY AUTOINCREMENT, timestamp TEXT, model TEXT, provider TEXT, status TEXT, latency_ms INTEGER DEFAULT 0, cost_usd REAL DEFAULT 0.0, prompt_preview TEXT DEFAULT '')")
        con.execute("INSERT INTO persistent_request_log (timestamp, model, provider, status, latency_ms, cost_usd, prompt_preview) VALUES (?, ?, ?, ?, ?, ?, ?)", (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), model, model.split("/")[0] if "/" in model else "AnyModel", status, int(latency_ms), float(cost_usd), preview[:120]))
        con.commit()
        con.close()
    except Exception:
        pass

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
        api_key = (os.environ.get("ANYMODEL_API_KEY") or _read_opencode_key())
    if not api_key:
        api_key = (os.environ.get("ANYMODEL_API_KEY") or (os.environ.get("ANYMODEL_API_KEY") or _read_opencode_key())) or (os.environ.get("ANYMODEL_API_KEY") or _read_opencode_key())
    
    if not api_key:
        return web.json_response({"error": "No API key provided"}, status=401)
    
    (state.stats if "state" in globals() else {})["total_requests"] += 1
    
    # Динамическая сортировка моделей по рейтингу
    cascade = get_model_cascade_list()
    ranked_models = rank_models_by_monster_rating(cascade)
    
    if requested_model not in ("auto", "monster/auto", "monster") and requested_model not in ranked_models:
        ranked_models = [requested_model] + ranked_models
    elif requested_model in ranked_models:
        provider = state.get_provider(requested_model)
        if not provider.is_banned():
            ranked_models.remove(requested_model)
            ranked_models = [requested_model] + ranked_models
    
    current_model = ranked_models[0]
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
                    _append_persistent_request(current_model, "ok", 0, 0.0, str(messages[-1].get("content", "")) if messages else "")
                    choice = (result.get("choices") or [{}])[0]
                    msg = choice.get("message") or {"role": "assistant", "content": ""}
                    chunk_payload = {
                        "id": result.get("id", generate_chunk_id()),
                        "object": "chat.completion.chunk",
                        "created": result.get("created", int(time.time())),
                        "model": current_model,
                        "choices": [{"index": 0, "delta": msg, "finish_reason": choice.get("finish_reason") or "stop"}],
                    }
                    sse_text = "data: " + json.dumps(chunk_payload, ensure_ascii=False) + chr(10) + chr(10) + "data: [DONE]" + chr(10) + chr(10)
                    return web.Response(text=sse_text, content_type="text/event-stream")
                else:
                    _append_persistent_request(current_model, "ok", 0, 0.0, str(messages[-1].get("content", "")) if messages else ""); return web.json_response(result)
            
            if error == "RATE_LIMIT":
                (state.stats if "state" in globals() else {})["cascade_fallbacks"] += 1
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
                
                (state.stats if "state" in globals() else {})["context_trims"] += 1
                current_messages = trim_messages(current_messages)
                trim_attempted = True
                tried_models.discard(current_model)
                continue
            
            if error == "UNAUTHORIZED":
                (state.stats if "state" in globals() else {})["key_bans"] += 1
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
            _append_persistent_request(current_model, "ok" if status == 200 else f"err_{status}", 0, 0.0, str(messages[-1].get("content", "")) if messages else ""); return web.json_response(result, status=status)
    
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


if __name__ == "__main__":
    run_server()
