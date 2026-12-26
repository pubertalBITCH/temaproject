[ДИРЕКТИВА ОРКЕСТР -> ПОДСИСТЕМА СВЕТОФОР 80/20]:
- [СТРАТЕГИЯ ОРКЕСТРА]: Фича сохраняет полную продуктовую ценность без кастрации. Оркестр распределяет работу по каналам (ORBITA 4.0 / OpenCode / Cline) и запускает 3-5 параллельных потоков только по непересекающимся файлам.
- [ТАКТИКА СВЕТОФОРА 80/20]: Внутри эпика Оркестр нарезает исполнение на чистые шаги: 80% 🟢 зелёные (<=3 файлов, параллельно, автопочинка тестов до 3 попыток) и 20% 🔴 красные (ядро/стыки/VPS, последовательно с полным прогоном тестов). В каждом промпте указывать: «Файлов: X/3 (список) | Канал: OpenCode/Cline/ORBITA | 💡 Запуск: в чистой вкладке (+)».
- [РЕВИЗИЯ ИДЕЙ]: Перед новой идеей проверь реестр фич, BACKLOG.md (с синонимами) и SYMBOLS.md — если скелет есть, развивай от него. Новые записи в BACKLOG.md сохраняй с 4-5 тегами-синонимами.
- [СИГНАЛ ЗАВЕРШЕНИЯ ОРБИТЫ]: После получения финального вывода от ORBITA 4.0 начинать ответ строго с маркера ГОТОВОГОТОВО и давать краткую сводку по результату.

# SESSION_ROLLING.md — живой журнал (FIFO 10)

> Авто-журнал для эстафеты между чатами. Только последние 10 шагов: свежие сверху, старше 10 удаляются.
> Перед копированием в внешний чат прогоняй через санитайзер (`python core/session_log.py sanitize --in handoff/SESSION_ROLLING.md --out <tmp>`), хоткей `Ctrl+Alt+J` делает это сам.

<!-- session-log:start -->
### 2026-12-27 01:10 | core
- Время: 2026-12-27 01:10
- Проект: core
- Запрос: push: msg
- Итог: msg (-) — core/push.py handoff/PROJECT_CONTEXT.md
- Файлы: -
- Статус: pushed
### 2026-12-27 01:10 | core
- Время: 2026-12-27 01:10
- Проект: core
- Запрос: push: msg
- Итог: msg (-) — core/push.py
- Файлы: -
- Статус: pushed
### 2026-12-27 01:10 | core
- Время: 2026-12-27 01:10
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed (no new commit)
### 2026-12-27 01:10 | core
- Время: 2026-12-27 01:10
- Проект: core
- Запрос: push: TASK-17 & TASK-18: add CLI flags to Snake autopilot and weak-model detector to cockpit
- Итог: TASK-17 & TASK-18: add CLI flags to Snake autopilot and weak-model detector to cockpit (72bf890) — символы: def find_weak_models | 4 files changed, 24 insertions(+), 8 deletions(-)
- Файлы: MASTER_TODO.md, core/cockpit.py, handoff/SYMBOLS.md, tests/test_cockpit.py
- Статус: committed
### 2026-12-27 00:34 | core
- Время: 2026-12-27 00:34
- Проект: core
- Запрос: push: TASK-15 & TASK-16: verify existing RAG/templates skeletons and extend MASTER_TODO Vitok 4
- Итог: TASK-15 & TASK-16: verify existing RAG/templates skeletons and extend MASTER_TODO Vitok 4 (6ad68b1) — 2 files changed, 9 insertions(+), 4 deletions(-)
- Файлы: BACKLOG.md, MASTER_TODO.md
- Статус: committed
### 2026-12-27 00:33 | core
- Время: 2026-12-27 00:33
- Проект: core
- Запрос: push: TASK-13 & TASK-14: add [БЮДЖЕТ ПРОМПТА] fuse and zero-phase GitHub R&D radar hook
- Итог: TASK-13 & TASK-14: add [БЮДЖЕТ ПРОМПТА] fuse and zero-phase GitHub R&D radar hook (7707278) — символы: def run_zero_phase_radar | 7 files changed, 55 insertions(+), 37 deletions(-)
- Файлы: BACKLOG.md, MASTER_TODO.md, core/new_project.py, handoff/DIRECTIVE.md, handoff/PROJECT_CONTEXT.md, handoff/SESSION_ROLLING.md (+1)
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
- Запрос: push: TASK-12: complete 13/13 MASTER_TODO pipeline with 100% green test suite
- Итог: TASK-12: complete 13/13 MASTER_TODO pipeline with 100% green test suite (8ecdbb8) — 3 files changed, 28 insertions(+), 28 deletions(-)
- Файлы: MASTER_TODO.md, handoff/SESSION_ROLLING.md, handoff/SYMBOLS.md
- Статус: committed
<!-- session-log:end -->
