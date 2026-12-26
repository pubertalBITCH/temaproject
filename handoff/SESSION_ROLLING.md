[ДИРЕКТИВА ОРКЕСТР -> ПОДСИСТЕМА СВЕТОФОР 80/20]:
- [СТРАТЕГИЯ ОРКЕСТРА]: Фича сохраняет полную продуктовую ценность без кастрации. Оркестр распределяет работу по каналам (ORBITA 4.0 / OpenCode / Cline) и запускает 3-5 параллельных потоков только по непересекающимся файлам.
- [ТАКТИКА СВЕТОФОРА 80/20]: Внутри эпика Оркестр нарезает исполнение на чистые шаги: 80% 🟢 зелёные (<=3 файлов, параллельно, автопочинка тестов до 3 попыток) и 20% 🔴 красные (ядро/стыки/VPS, последовательно с полным прогоном тестов). В каждом промпте указывать: «Файлов: X/3 (список) | Канал: OpenCode/Cline/ORBITA | 💡 Запуск: в чистой вкладке (+)».
- [РЕВИЗИЯ ИДЕЙ]: Перед новой идеей проверь реестр фич, BACKLOG.md (с синонимами) и SYMBOLS.md — если скелет есть, развивай от него. Новые записи в BACKLOG.md сохраняй с 4-5 тегами-синонимами.
- [СИГНАЛ ЗАВЕРШЕНИЯ ОРБИТЫ]: После получения финального вывода от ORBITA 4.0 начинать ответ строго с маркера ГОТОВОГОТОВО и давать краткую сводку по результату.

# SESSION_ROLLING.md — живой журнал (FIFO 10)

> Авто-журнал для эстафеты между чатами. Только последние 10 шагов: свежие сверху, старше 10 удаляются.
> Перед копированием в внешний чат прогоняй через санитайзер (`python core/session_log.py sanitize --in handoff/SESSION_ROLLING.md --out <tmp>`), хоткей `Ctrl+Alt+J` делает это сам.

<!-- session-log:start -->
### 2026-12-27 00:33 | core
- Время: 2026-12-27 00:33
- Проект: core
- Запрос: push: msg
- Итог: msg (-) — core/push.py handoff/PROJECT_CONTEXT.md
- Файлы: -
- Статус: pushed
### 2026-12-27 00:33 | core
- Время: 2026-12-27 00:33
- Проект: core
- Запрос: push: msg
- Итог: msg (-) — core/push.py
- Файлы: -
- Статус: pushed
### 2026-12-27 00:33 | core
- Время: 2026-12-27 00:33
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed (no new commit)
### 2026-12-27 00:33 | core
- Время: 2026-12-27 00:33
- Проект: core
- Запрос: push: TASK-12: complete 13/13 MASTER_TODO pipeline with 100% green test suite
- Итог: TASK-12: complete 13/13 MASTER_TODO pipeline with 100% green test suite (8ecdbb8) — 3 files changed, 28 insertions(+), 28 deletions(-)
- Файлы: MASTER_TODO.md, handoff/SESSION_ROLLING.md, handoff/SYMBOLS.md
- Статус: committed
### 2026-12-27 00:33 | core
- Время: 2026-12-27 00:33
- Проект: core
- Запрос: push: msg
- Итог: msg (-) — core/push.py handoff/PROJECT_CONTEXT.md
- Файлы: -
- Статус: pushed
### 2026-12-27 00:33 | core
- Время: 2026-12-27 00:33
- Проект: core
- Запрос: push: msg
- Итог: msg (-) — core/push.py
- Файлы: -
- Статус: pushed
### 2026-12-27 00:33 | core
- Время: 2026-12-27 00:33
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed (no new commit)
### 2026-12-27 00:33 | core
- Время: 2026-12-27 00:33
- Проект: core
- Запрос: push: TASK-11: add auto-refill from BACKLOG.md in Snake autopilot
- Итог: TASK-11: add auto-refill from BACKLOG.md in Snake autopilot (d261c27) — символы: def refill_from_backlog, def test_refill_from_backlog | 4 files changed, 48 insertions(+), 5 deletions(-)
- Файлы: MASTER_TODO.md, core/autopilot.py, handoff/SYMBOLS.md, tests/test_autopilot_snake.py
- Статус: committed
### 2026-12-27 00:33 | core
- Время: 2026-12-27 00:33
- Проект: core
- Запрос: push: TASK-10: add unified CLI cockpit telemetry dashboard with unit tests
- Итог: TASK-10: add unified CLI cockpit telemetry dashboard with unit tests (8f08cec) — символы: def check_local_port, def get_todo_progress, def get_router_top_models, def render_cockpit_report, def main (+2) | 5 files chan...
- Файлы: MASTER_TODO.md, core/cockpit.py, handoff/REPO_MAP.md, handoff/SYMBOLS.md, tests/test_cockpit.py
- Статус: committed
### 2026-12-27 00:32 | core+inquisitor
- Время: 2026-12-27 00:32
- Проект: core+inquisitor
- Запрос: push: TASK-07 to TASK-09: 87/87 core tests green, live daemons 8045 and 8090 verified
- Итог: TASK-07 to TASK-09: 87/87 core tests green, live daemons 8045 and 8090 verified (12f1a97) — символы: class OrdoRemoteBot, def test_04_private_bot_purges_non_latin1_ua, class _PytestShim, class mark, def anyio | 9 file...
- Файлы: 03_INQUISITOR/inquisitor_daemon.py, MASTER_TODO.md, core/new_project.py, handoff/REPO_MAP.md, handoff/SESSION_ROLLING.md, handoff/SYMBOLS.md (+3)
- Статус: committed
<!-- session-log:end -->
