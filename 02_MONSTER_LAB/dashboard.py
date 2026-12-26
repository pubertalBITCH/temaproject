#!/usr/bin/env python3
"""Monster Lab Dashboard server (02_MONSTER_LAB).

Provides /api/telemetry that reads router_telemetry.json and SQLite DB,
returns live router mode, model ratings (1-10★), request history, latency, cost.
Handles missing/corrupt JSON with safe fallback. CORS enabled.

Integrates with local_bridge.py telemetry system.
"""
from __future__ import annotations

import json
import os
import sqlite3
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any

# Пути к телеметрии (те же что в local_bridge.py)
TELEMETRY_DIR = Path(__file__).parent
ROUTER_TELEMETRY_PATH = Path(os.getenv("ROUTER_TELEMETRY_PATH", str(TELEMETRY_DIR / "router_telemetry.json")))
TELEMETRY_DB_PATH = TELEMETRY_DIR / "ai_router_stats.db"
OPENCODE_CONFIG_PATH = Path(__file__).parent.parent / "opencode.json"
DEFAULT_PORT = int(os.getenv("MONSTER_DASHBOARD_PORT", "8765"))


def _safe_load_json(path: Path) -> dict[str, Any]:
    """Read JSON with safe fallback."""
    fallback: dict[str, Any] = {}
    try:
        if not path.exists():
            return fallback
        raw = path.read_text(encoding="utf-8")
        data = json.loads(raw)
        if not isinstance(data, dict):
            return fallback
        return data
    except Exception:
        return fallback


def _load_model_stats_from_db() -> dict[str, dict[str, Any]]:
    """Загружает статистику моделей из SQLite."""
    result: dict[str, dict[str, Any]] = {}
    try:
        if not TELEMETRY_DB_PATH.exists():
            return result
            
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
                "total_latency_ms": total_latency,
                "total_cost_usd": total_cost,
                "sum_ratings": sum_ratings,
                "count_ratings": count_ratings,
            }
        
        conn.close()
    except Exception:
        pass
    
    return result


def _load_recent_requests_from_db(limit: int = 100) -> list[dict[str, Any]]:
    """Загружает последние запросы из SQLite."""
    result: list[dict[str, Any]] = []
    try:
        if not TELEMETRY_DB_PATH.exists():
            return result
            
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


def _load_all_models_from_opencode() -> dict[str, dict[str, Any]]:
    """Загружает ВСЕ модели из opencode.json."""
    models: dict[str, dict[str, Any]] = {}
    
    if OPENCODE_CONFIG_PATH.exists():
        data = _safe_load_json(OPENCODE_CONFIG_PATH)
        providers = data.get("provider", {})
        
        for provider_name, provider_data in providers.items():
            if not isinstance(provider_data, dict):
                continue
                
            provider_models = provider_data.get("models", {})
            provider_display_name = provider_data.get("name", provider_name)
            
            for model_id, model_config in provider_models.items():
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
    
    return models


def merge_all_telemetry() -> dict[str, Any]:
    """Объединяет телеметрию из JSON и SQLite."""
    # Загружаем JSON
    json_data = _safe_load_json(ROUTER_TELEMETRY_PATH)
    
    # Загружаем из SQLite
    db_stats = _load_model_stats_from_db()
    db_requests = _load_recent_requests_from_db()
    
    # Загружаем все модели из opencode.json
    all_models = _load_all_models_from_opencode()
    
    # Объединяем статистику моделей
    models: dict[str, Any] = {}
    
    # Из JSON
    for model, stats in json_data.get("models", {}).items():
        models[model] = stats.copy()
    
    # Из SQLite (имеет приоритет для метрик)
    for model, stats in db_stats.items():
        total = stats.get("total", 0)
        successes = stats.get("successes", 0)
        sum_ratings = stats.get("sum_ratings", 0)
        count_ratings = stats.get("count_ratings", 0)
        total_latency = stats.get("total_latency_ms", 0)
        total_cost = stats.get("total_cost_usd", 0)
        
        models[model] = {
            "total": total,
            "successes": successes,
            "ratings": [sum_ratings / count_ratings] if count_ratings > 0 else [],
            "latencies_ms": [total_latency] if total_latency > 0 else [],
            "costs_usd": [total_cost] if total_cost > 0 else [],
        }
    
    # Добавляем модели без статистики (из каталога opencode.json)
    for model_id, model_info in all_models.items():
        if model_id not in models:
            models[model_id] = {
                "total": 0,
                "successes": 0,
                "ratings": [],
                "latencies_ms": [],
                "costs_usd": [],
            }
    
    # Объединяем запросы
    json_requests = json_data.get("requests", [])
    all_requests = json_requests + db_requests
    
    # Удаляем дубликаты по времени и модели
    seen = set()
    unique_requests = []
    for req in reversed(all_requests):
        key = (req.get("ts", ""), req.get("model", ""))
        if key not in seen:
            seen.add(key)
            unique_requests.append(req)
    
    return {
        "router_mode": json_data.get("router_mode", "auto"),
        "models": models,
        "requests": list(reversed(unique_requests))[-100:],
        "updated_at": json_data.get("updated_at"),
        "all_models_catalog": all_models,
    }


def compute_model_ratings(telemetry: dict[str, Any]) -> dict[str, Any]:
    """Aggregate per-model stats: avg rating (1-10), success %, latency, cost."""
    models = telemetry.get("models", {})
    result: dict[str, Any] = {}
    
    for name, stats in models.items():
        if not isinstance(stats, dict):
            continue
        
        ratings = stats.get("ratings", [])
        successes = stats.get("successes", 0)
        total = stats.get("total", max(len(ratings), 1))
        latencies = stats.get("latencies_ms", [])
        costs = stats.get("costs_usd", [])
        
        avg_rating = round(sum(ratings) / len(ratings), 2) if ratings else None
        
        # Вычисляем среднюю задержку
        avg_latency = None
        if latencies:
            avg_latency = round(sum(latencies) / len(latencies))
        elif total > 0 and isinstance(stats.get("total_latency_ms"), (int, float)):
            avg_latency = round(stats["total_latency_ms"] / total)
        
        result[name] = {
            "avg_rating": avg_rating,
            "success_rate": round(successes / total * 100, 1) if total else 0.0,
            "avg_latency_ms": avg_latency,
            "total_cost_usd": round(sum(costs), 4) if costs else 0.0,
            "count": total,
        }
    
    return result


class MonsterDashboardHandler(BaseHTTPRequestHandler):
    def _send_json(self, payload: dict[str, Any], status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        if self.path in ("/api/telemetry", "/api/stats"):
            telemetry = merge_all_telemetry()
            ratings = compute_model_ratings(telemetry)
            
            # Обогащаем модели информацией из каталога
            all_models = telemetry.get("all_models_catalog", {})
            enriched_ratings = {}
            
            for model_id, rating_info in ratings.items():
                model_info = all_models.get(model_id, {})
                enriched_ratings[model_id] = {
                    **rating_info,
                    "name": model_info.get("name", model_id),
                    "provider": model_info.get("provider"),
                    "provider_display": model_info.get("provider_display"),
                }
            
            payload = {
                "router_mode": telemetry.get("router_mode"),
                "updated_at": telemetry.get("updated_at"),
                "models": enriched_ratings,
                "requests": telemetry.get("requests", [])[-20:],
                "total_models": len(all_models),
            }
            self._send_json(payload)
            return
            
        if self.path in ("/", "/index.html"):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(INDEX_HTML.encode("utf-8"))
            return
            
        self.send_response(404)
        self.end_headers()

    def log_message(self, fmt: str, *args: Any) -> None:  # silent
        pass


INDEX_HTML = """<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<title>Monster Lab • Dashboard</title>
<style>
body{font-family:system-ui;margin:2rem;background:#0b0f14;color:#e6edf3}
h1{margin:0 0 1rem;font-size:1.8rem}
.card{background:#161b22;border:1px solid #30363d;border-radius:8px;padding:1rem;margin-bottom:1rem}
table{width:100%;border-collapse:collapse}
th,td{padding:.5rem;text-align:left;border-bottom:1px solid #30363d}
.status{display:inline-block;padding:.2rem .6rem;border-radius:999px;font-size:.8rem}
.online{background:#238636;color:#fff}.offline{background:#da3633;color:#fff}
button{background:#238636;color:#fff;border:none;padding:.4rem .8rem;border-radius:4px;cursor:pointer}
.search-box{width:100%;padding:0.5rem;margin-bottom:1rem;background:#0d1116;border:1px solid #30363d;color:#e6edf3;border-radius:4px}
.rating-9{color:#3fb950}.rating-8{color:#a5d6ff}.rating-7{color:#ffa657}.rating-low{color:#f85149}
</style>
</head>
<body>
<h1>🧠 Monster Lab — Аналитика моделей</h1>
<div class="card">
  <div style="display:flex;gap:1rem;align-items:center;margin-bottom:1rem">
    <div>Режим роутера: <b id="mode">—</b></div>
    <div id="status" class="status offline">Оффлайн</div>
    <button onclick="refresh()">↻ Обновить</button>
  </div>
  <div>Всего моделей в каталоге: <b id="total_models">0</b></div>
</div>
<div class="card">
  <h3>🤖 Каталог моделей</h3>
  <input type="text" class="search-box" id="search" placeholder="Поиск модели..." oninput="filterModels()">
  <div id="models"></div>
</div>
<div class="card">
  <h3>📜 Последние запросы</h3>
  <div id="requests"></div>
</div>
<script>
let allModels = {};
let timer = null;

async function refresh() {
  const statusEl = document.getElementById('status');
  try {
    const r = await fetch('/api/telemetry');
    const data = await r.json();
    document.getElementById('mode').textContent = data.router_mode || 'auto';
    document.getElementById('total_models').textContent = data.total_models || 0;
    statusEl.textContent = 'Онлайн';
    statusEl.className = 'status online';
    allModels = data.models || {};
    renderModels(allModels);
    renderRequests(data.requests || []);
  } catch (e) {
    statusEl.textContent = 'Оффлайн';
    statusEl.className = 'status offline';
  }
}

function filterModels() {
  const search = document.getElementById('search').value.toLowerCase();
  const filtered = {};
  for (const [id, m] of Object.entries(allModels)) {
    if (id.toLowerCase().includes(search) || (m.name || '').toLowerCase().includes(search)) {
      filtered[id] = m;
    }
  }
  renderModels(filtered);
}

function renderModels(models) {
  const el = document.getElementById('models');
  if (!Object.keys(models).length) { el.innerHTML = '<i>Нет данных о моделях</i>'; return; }
  
  // Сортируем по рейтингу
  const sorted = Object.entries(models).sort((a, b) => (b[1].avg_rating || 0) - (a[1].avg_rating || 0));
  
  let html = '<table><tr><th>Провайдер</th><th>Модель</th><th>★ Рейтинг</th><th>Успех %</th><th>Задержка (мс)</th><th>Стоимость $</th><th>Запросов</th></tr>';
  for (const [id, m] of sorted) {
    const rating = m.avg_rating;
    const ratingClass = rating >= 9 ? 'rating-9' : rating >= 8 ? 'rating-8' : rating >= 7 ? 'rating-7' : rating ? 'rating-low' : '';
    html += `<tr>
      <td><code>${m.provider_display || m.provider || '—'}</code></td>
      <td><code>${id}</code><br><small style="color:#8b949e">${m.name || ''}</small></td>
      <td class="${ratingClass}">${rating ? rating.toFixed(1) + '★' : '—'}</td>
      <td>${m.success_rate ? m.success_rate.toFixed(1) + '%' : '0%'}</td>
      <td>${m.avg_latency_ms ? m.avg_latency_ms + 'ms' : '—'}</td>
      <td>${m.total_cost_usd ? '$' + m.total_cost_usd.toFixed(4) : '$0'}</td>
      <td>${m.count || 0}</td>
    </tr>`;
  }
  html += '</table>';
  el.innerHTML = html;
}

function renderRequests(reqs) {
  const el = document.getElementById('requests');
  if (!reqs.length) { el.innerHTML = '<i>Нет запросов</i>'; return; }
  let html = '<table><tr><th>Время</th><th>Модель</th><th>Канал</th><th>Статус</th><th>Задержка</th><th>★</th></tr>';
  for (const r of reqs.slice().reverse()) {
    const statusClass = r.status === 'success' ? 'online' : 'offline';
    html += `<tr>
      <td><small>${r.ts || ''}</small></td>
      <td><code>${r.model || ''}</code></td>
      <td>${(r.model||'').includes('pro')||(r.model||'').includes('sonnet')||(r.model||'').includes('glm-5')?'🔴 HEAVY':'🟢 ECO'}</td>
      <td><span class="status ${statusClass}">${r.status || ''}</span></td>
      <td>${r.latency_ms ? r.latency_ms + 'ms' : '—'}</td>
      <td>${r.rating ? r.rating + '★' : '—'}</td>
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


def run_server(host: str = "127.0.0.1", port: int = DEFAULT_PORT) -> None:
    server = HTTPServer((host, port), MonsterDashboardHandler)
    print(f"Monster Dashboard listening on http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    run_server()
