[ДИРЕКТИВА ОРКЕСТР -> ПОДСИСТЕМА СВЕТОФОР 80/20]:
- [СТРАТЕГИЯ ОРКЕСТРА]: Фича сохраняет полную продуктовую ценность без кастрации. Оркестр распределяет работу по каналам (ORBITA 4.0 / OpenCode / Cline) и запускает 3-5 параллельных потоков только по непересекающимся файлам.
- [ТАКТИКА СВЕТОФОРА 80/20]: Внутри эпика Оркестр нарезает исполнение на чистые шаги: 80% 🟢 зелёные (<=3 файлов, параллельно, автопочинка тестов до 3 попыток) и 20% 🔴 красные (ядро/стыки/VPS, последовательно с полным прогоном тестов). В каждом промпте указывать: «Файлов: X/3 (список) | Канал: OpenCode/Cline/ORBITA | 💡 Запуск: в чистой вкладке (+)».
- [РЕВИЗИЯ ИДЕЙ]: Перед новой идеей проверь реестр фич, BACKLOG.md (с синонимами) и SYMBOLS.md — если скелет есть, развивай от него. Новые записи в BACKLOG.md сохраняй с 4-5 тегами-синонимами.
- [СИГНАЛ ЗАВЕРШЕНИЯ ОРБИТЫ]: После получения финального вывода от ORBITA 4.0 начинать ответ строго с маркера ГОТОВОГОТОВО и давать краткую сводку по результату.

# SESSION_ROLLING.md — живой журнал (FIFO 10)

> Авто-журнал для эстафеты между чатами. Только последние 10 шагов: свежие сверху, старше 10 удаляются.
> Перед копированием в внешний чат прогоняй через санитайзер (`python core/session_log.py sanitize --in handoff/SESSION_ROLLING.md --out <tmp>`), хоткей `Ctrl+Alt+J` делает это сам.

<!-- session-log:start -->
### 2026-12-27 01:44 | core
- Время: 2026-12-27 01:44
- Проект: core
- Запрос: push: msg
- Итог: msg (-) — core/push.py handoff/PROJECT_CONTEXT.md
- Файлы: -
- Статус: pushed
### 2026-12-27 01:44 | core
- Время: 2026-12-27 01:44
- Проект: core
- Запрос: push: msg
- Итог: msg (-) — core/push.py
- Файлы: -
- Статус: pushed
### 2026-12-27 01:44 | core
- Время: 2026-12-27 01:44
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed (no new commit)
### 2026-12-27 01:21 | core+inquisitor+monster_lab
- Время: 2026-12-27 01:21
- Проект: core+inquisitor+monster_lab
- Запрос: push: TASK-24 to TASK-26: complete Block A core upgrades (alert dedup, dashboard channel tag, 90/90 tests)
- Итог: TASK-24 to TASK-26: complete Block A core upgrades (alert dedup, dashboard channel tag, 90/90 tests) (d24fa19) — символы: def should_emit_alert | 4 files changed, 29 insertions(+), 17 deletions(-)
- Файлы: 02_MONSTER_LAB/dashboard.py, 03_INQUISITOR/inquisitor_daemon.py, MASTER_TODO.md, handoff/SYMBOLS.md
- Статус: committed
### 2026-12-27 01:21 | core
- Время: 2026-12-27 01:21
- Проект: core
- Запрос: push: msg
- Итог: msg (-) — core/push.py handoff/PROJECT_CONTEXT.md
- Файлы: -
- Статус: pushed
### 2026-12-27 01:21 | core
- Время: 2026-12-27 01:21
- Проект: core
- Запрос: push: msg
- Итог: msg (-) — core/push.py
- Файлы: -
- Статус: pushed
### 2026-12-27 01:21 | core
- Время: 2026-12-27 01:21
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed (no new commit)
### 2026-12-27 01:19 | core
- Время: 2026-12-27 01:19
- Проект: core
- Запрос: push: TASK-22 & TASK-23: add auto-tuning for opencode.json and GitHub Actions CI guard
- Итог: TASK-22 & TASK-23: add auto-tuning for opencode.json and GitHub Actions CI guard (9100bbf) — символы: def tune_opencode_router, def main | 4 files changed, 72 insertions(+), 5 deletions(-)
- Файлы: .github/workflows/ci.yml, MASTER_TODO.md, core/cockpit.py, handoff/SYMBOLS.md
- Статус: committed
### 2026-12-27 01:18 | core
- Время: 2026-12-27 01:18
- Проект: core
- Запрос: push: TASK-21: add parallel ThreadPoolExecutor runner and unit tests to orchestrator
- Итог: TASK-21: add parallel ThreadPoolExecutor runner and unit tests to orchestrator (be0c17c) — символы: def run_parallel_batch, def _exec_one, class OrchestratorParallelTestCase, def test_file_locks_and_card_limits | 4 fi...
- Файлы: MASTER_TODO.md, core/orchestrator.py, handoff/SYMBOLS.md, tests/test_orchestrator_parallel.py
- Статус: committed
### 2026-12-27 01:16 | core+monster_lab
- Время: 2026-12-27 01:16
- Проект: core+monster_lab
- Запрос: push: TASK-20: add auto-quarantine penalty for failing models in local_bridge
- Итог: TASK-20: add auto-quarantine penalty for failing models in local_bridge (2df02af) — 3 files changed, 41 insertions(+), 18 deletions(-)
- Файлы: 02_MONSTER_LAB/local_bridge.py, MASTER_TODO.md, handoff/SYMBOLS.md
- Статус: committed
<!-- session-log:end -->
