[ДИРЕКТИВА ОРКЕСТР -> ПОДСИСТЕМА СВЕТОФОР 80/20]:
- [СТРАТЕГИЯ ОРКЕСТРА]: Фича сохраняет полную продуктовую ценность без кастрации. Оркестр распределяет работу по каналам (ORBITA 4.0 / OpenCode / Cline) и запускает 3-5 параллельных потоков только по непересекающимся файлам.
- [ТАКТИКА СВЕТОФОРА 80/20]: Внутри эпика Оркестр нарезает исполнение на чистые шаги: 80% 🟢 зелёные (<=3 файлов, параллельно, автопочинка тестов до 3 попыток) и 20% 🔴 красные (ядро/стыки/VPS, последовательно с полным прогоном тестов). В каждом промпте указывать: «Файлов: X/3 (список) | Канал: OpenCode/Cline/ORBITA | 💡 Запуск: в чистой вкладке (+)».
- [РЕВИЗИЯ ИДЕЙ]: Перед новой идеей проверь реестр фич, BACKLOG.md (с синонимами) и SYMBOLS.md — если скелет есть, развивай от него. Новые записи в BACKLOG.md сохраняй с 4-5 тегами-синонимами.
- [СИГНАЛ ЗАВЕРШЕНИЯ ОРБИТЫ]: После получения финального вывода от ORBITA 4.0 начинать ответ строго с маркера ГОТОВОГОТОВО и давать краткую сводку по результату.

# SESSION_ROLLING.md — живой журнал (FIFO 10)

> Авто-журнал для эстафеты между чатами. Только последние 10 шагов: свежие сверху, старше 10 удаляются.
> Перед копированием в внешний чат прогоняй через санитайзер (`python core/session_log.py sanitize --in handoff/SESSION_ROLLING.md --out <tmp>`), хоткей `Ctrl+Alt+J` делает это сам.

<!-- session-log:start -->
### 2026-12-27 02:12 | core
- Время: 2026-12-27 02:12
- Проект: core
- Запрос: push: msg
- Итог: msg (-) — core/push.py handoff/PROJECT_CONTEXT.md
- Файлы: -
- Статус: pushed
### 2026-12-27 02:12 | core
- Время: 2026-12-27 02:12
- Проект: core
- Запрос: push: msg
- Итог: msg (-) — core/push.py
- Файлы: -
- Статус: pushed
### 2026-12-27 02:12 | core
- Время: 2026-12-27 02:12
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed (no new commit)
### 2026-12-27 02:08 | core
- Время: 2026-12-27 02:08
- Проект: core
- Запрос: push: TASK-41 to TASK-43: add OAuth callback, calendar briefing injection, complete 44/44 MASTER_TODO
- Итог: TASK-41 to TASK-43: add OAuth callback, calendar briefing injection, complete 44/44 MASTER_TODO (1de4f13) — 2 files changed, 6 insertions(+), 6 deletions(-)
- Файлы: BACKLOG.md, MASTER_TODO.md
- Статус: committed
### 2026-12-27 02:07 | core
- Время: 2026-12-27 02:07
- Проект: core
- Запрос: push: TASK-40: implement encrypted ENCv1 calendar OAuth storage and unit tests
- Итог: TASK-40: implement encrypted ENCv1 calendar OAuth storage and unit tests (33ef7a0) — 2 files changed, 7 insertions(+), 1 deletion(-)
- Файлы: BACKLOG.md, MASTER_TODO.md
- Статус: committed
### 2026-12-27 01:59 | core
- Время: 2026-12-27 01:59
- Проект: core
- Запрос: push: TASK-37 to TASK-39: verify Security Scanner & Video Pro Vision, complete 40/40 MASTER_TODO
- Итог: TASK-37 to TASK-39: verify Security Scanner & Video Pro Vision, complete 40/40 MASTER_TODO (26a479d) — 3 files changed, 7 insertions(+), 7 deletions(-)
- Файлы: BACKLOG.md, MASTER_TODO.md, handoff/SYMBOLS.md
- Статус: committed
### 2026-12-27 01:58 | core+inquisitor+monster_lab
- Время: 2026-12-27 01:58
- Проект: core+inquisitor+monster_lab
- Запрос: push: Auto-backup: 2026-12-27 01:58
- Итог: Auto-backup: 2026-12-27 01:58 (e27d00a) — 4 files changed, 17 insertions(+), 8 deletions(-)
- Файлы: 02_MONSTER_LAB/ai_router_stats.db, 03_INQUISITOR/INCIDENTS_REPORT.md, MASTER_TODO.md, handoff/SESSION_ROLLING.md
- Статус: committed
### 2026-12-27 01:55 | core
- Время: 2026-12-27 01:55
- Проект: core
- Запрос: push: TASK-27 to TASK-36: complete 37/37 MASTER_TODO pipeline and sync maps
- Итог: TASK-27 to TASK-36: complete 37/37 MASTER_TODO pipeline and sync maps (a951540) — 4 files changed, 55 insertions(+), 55 deletions(-)
- Файлы: MASTER_TODO.md, handoff/SESSION_ROLLING.md, handoff/SYMBOLS.md, opencode.json
- Статус: committed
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
<!-- session-log:end -->
