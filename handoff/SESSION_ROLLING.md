[ДИРЕКТИВА ОРКЕСТР -> ПОДСИСТЕМА СВЕТОФОР 80/20]:
- [СТРАТЕГИЯ ОРКЕСТРА]: Фича сохраняет полную продуктовую ценность без кастрации. Оркестр распределяет работу по каналам (ORBITA 4.0 / OpenCode / Cline) и запускает 3-5 параллельных потоков только по непересекающимся файлам.
- [ТАКТИКА СВЕТОФОРА 80/20]: Внутри эпика Оркестр нарезает исполнение на чистые шаги: 80% 🟢 зелёные (<=3 файлов, параллельно, автопочинка тестов до 3 попыток) и 20% 🔴 красные (ядро/стыки/VPS, последовательно с полным прогоном тестов). В каждом промпте указывать: «Файлов: X/3 (список) | Канал: OpenCode/Cline/ORBITA | 💡 Запуск: в чистой вкладке (+)».
- [РЕВИЗИЯ ИДЕЙ]: Перед новой идеей проверь реестр фич, BACKLOG.md (с синонимами) и SYMBOLS.md — если скелет есть, развивай от него. Новые записи в BACKLOG.md сохраняй с 4-5 тегами-синонимами.
- [СИГНАЛ ЗАВЕРШЕНИЯ ОРБИТЫ]: После получения финального вывода от ORBITA 4.0 начинать ответ строго с маркера ГОТОВОГОТОВО и давать краткую сводку по результату.

# SESSION_ROLLING.md — живой журнал (FIFO 10)

> Авто-журнал для эстафеты между чатами. Только последние 10 шагов: свежие сверху, старше 10 удаляются.
> Перед копированием в внешний чат прогоняй через санитайзер (`python core/session_log.py sanitize --in handoff/SESSION_ROLLING.md --out <tmp>`), хоткей `Ctrl+Alt+J` делает это сам.

<!-- session-log:start -->
### 2026-12-27 00:31 | core
- Время: 2026-12-27 00:31
- Проект: core
- Запрос: push: msg
- Итог: msg (-) — core/push.py handoff/PROJECT_CONTEXT.md
- Файлы: -
- Статус: pushed
### 2026-12-27 00:31 | core
- Время: 2026-12-27 00:31
- Проект: core
- Запрос: push: msg
- Итог: msg (-) — core/push.py
- Файлы: -
- Статус: pushed
### 2026-12-27 00:31 | core
- Время: 2026-12-27 00:31
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed (no new commit)
### 2026-12-27 00:31 | core+inquisitor
- Время: 2026-12-27 00:31
- Проект: core+inquisitor
- Запрос: push: TASK-05: add action endpoints and control buttons to Inquisitor dashboard
- Итог: TASK-05: add action endpoints and control buttons to Inquisitor dashboard (254b910) — 4 files changed, 10 insertions(+), 4 deletions(-)
- Файлы: 03_INQUISITOR/dashboard.html, 03_INQUISITOR/inquisitor_daemon.py, MASTER_TODO.md, handoff/SYMBOLS.md
- Статус: committed
### 2026-12-27 00:30 | core
- Время: 2026-12-27 00:30
- Проект: core
- Запрос: push: TASK-04: implement Snake autopilot queue runner with batching and rollback
- Итог: TASK-04: implement Snake autopilot queue runner with batching and rollback (efafc40) — символы: class TodoItem, def parse_master_todo, def next_pending_batch, def mark_task_done, def rollback_files (+3) | 5 files chan...
- Файлы: MASTER_TODO.md, core/autopilot.py, handoff/REPO_MAP.md, handoff/SYMBOLS.md, tests/test_autopilot_snake.py
- Статус: committed
### 2026-12-27 00:30 | core
- Время: 2026-12-27 00:30
- Проект: core
- Запрос: push: TASK-03: implement GitHub R&D radar and skill finder with unit tests
- Итог: TASK-03: implement GitHub R&D radar and skill finder with unit tests (c3f0cfe) — символы: class RepoHit, def rank_github_items, def search_github_solutions, def format_radar_markdown, def main (+2) | 5 files changed,...
- Файлы: MASTER_TODO.md, core/github_radar.py, handoff/REPO_MAP.md, handoff/SYMBOLS.md, tests/test_github_radar.py
- Статус: committed
### 2026-12-27 00:30 | core+monster_lab
- Время: 2026-12-27 00:30
- Проект: core+monster_lab
- Запрос: push: TASK-02: add latency-aware scoring in MONSTER_LAB local_bridge
- Итог: TASK-02: add latency-aware scoring in MONSTER_LAB local_bridge (738e2e5) — 3 files changed, 27 insertions(+), 17 deletions(-)
- Файлы: 02_MONSTER_LAB/local_bridge.py, MASTER_TODO.md, handoff/SYMBOLS.md
- Статус: committed
### 2026-12-27 00:30 | core+inquisitor+monster_lab
- Время: 2026-12-27 00:30
- Проект: core+inquisitor+monster_lab
- Запрос: push: TASK-01: sanitize tracked repo privacy markers (4/4 guard tests OK)
- Итог: TASK-01: sanitize tracked repo privacy markers (4/4 guard tests OK) (dee115f) — символы: class Ordoprivate, def test_04_private | 14 files changed, 395 insertions(+), 423 deletions(-)
- Файлы: 02_MONSTER_LAB/local_bridge.py, 03_INQUISITOR/INCIDENTS_REPORT.md, 03_INQUISITOR/dashboard.html, 03_INQUISITOR/inquisitor_daemon.py, BACKLOG.md, IDEAS_BACKLOG.md (+8)
- Статус: committed
### 2026-12-27 00:29 | core
- Время: 2026-12-27 00:29
- Проект: core
- Запрос: push: Sir Vision v2.0: fix sys.path in sync_symbols.py
- Итог: Sir Vision v2.0: fix sys.path in sync_symbols.py (91ef6be) — 2 files changed, 3 insertions(+), 3 deletions(-)
- Файлы: core/sync_symbols.py, handoff/SYMBOLS.md
- Статус: committed
### 2026-12-27 00:29 | core
- Время: 2026-12-27 00:29
- Проект: core
- Запрос: push: Sir Vision v2.0: sync directives across hot caches and sanitize public SYMBOLS.md
- Итог: Sir Vision v2.0: sync directives across hot caches and sanitize public SYMBOLS.md (15b3ecc) — 7 files changed, 57 insertions(+), 3061 deletions(-)
- Файлы: core/sync_directives.py, core/sync_symbols.py, handoff/DIRECTIVE.md, handoff/PROJECT_CONTEXT.md, handoff/REPO_MAP.md, handoff/SESSION_ROLLING.md (+1)
- Статус: committed
<!-- session-log:end -->
