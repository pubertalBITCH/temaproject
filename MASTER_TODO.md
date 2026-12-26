# MASTER_TODO.md — Единый сквозной конвейер дел KOSMODROM (СЭР ВИЖН v2.0)

> Правило конвейера: идём сверху вниз по порядку, доводим каждый пункт на 100% (код + тесты + интеграция + коммит) и сразу переходим к следующему.

## Очередь исполнения (по рейтингу эффективности)

- [x] **[TASK-00] Базовый каркас «СЭР ВИЖН v2.0»** — `handoff/DIRECTIVE.md`, `core/sync_symbols.py`, `core/session_log.py`, `core/orchestrator.py`, `core/nightly_sweeper.py` (`#core #sir-vision #done`)
- [x] **[TASK-01] 🟢 Починить приватный страж репозитория (`test_hot_cache_guard.py`)** — убрать упоминания приватных маркеров из отслеживаемых файлов (`03_INQUISITOR/INCIDENTS_REPORT.md`, `archive/root_cleanup/*` и др.) и убедиться, что все тесты `tests/test_hot_cache_guard.py` зелёные (`#core #tests #privacy #green`)
- [x] **[TASK-02] 🟢 Latency-роутинг в `02_MONSTER_LAB/local_bridge.py`** — подключить реальную метрику `latency_ms` из `ai_router_stats.db` в `_compute_model_score` (штраф за медленные ответы > 5000 мс и бонус за быстрые < 1500 мс) + юнит-тест (`#monster_lab #router #latency #green`)
- [x] **[TASK-03] 🟢 GitHub R&D-радар и поисковик скиллов (`core/github_radar.py`)** — CLI/модуль поиска готовых open-source решений и MCP-инструментов по запросу через GitHub API с фильтрацией по звёздам/свежести + 4–5 тегов и юнит-тест (`#core #github #radar #skills #green`)
- [x] **[TASK-04] 🟢 Автопилот-конвейер «Змейка» (`core/autopilot.py`)** — цикл чтения незакрытых задач из `MASTER_TODO.md`, блокировка файлов (`orchestrator.py`), запуск `unittest` с авто-откатом при провале и отчёт в `SESSION_ROLLING.md` (`#core #autopilot #snake #automation #green`)
- [x] **[TASK-05] 🔴 Пульт управления на дашборде Инквизитора (`03_INQUISITOR/inquisitor_daemon.py` + `dashboard.html`)** — добавить POST-эндпоинты `/api/action/conclave`, `/api/action/nightly`, `/api/action/sync-symbols` и интерактивные кнопки запуска на дашборде `:8090` (`#inquisitor #dashboard #ui #heavy`)
- [x] **[TASK-06] 🔴 Финальный прогон всех тестов ядра и синхронизация релиза** — прогон `unittest` + `sync_symbols.py` + `sync_directives.py` + коммит и отчёт (`#core #release #verify #heavy`)