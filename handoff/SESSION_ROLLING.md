[ДИРЕКТИВА СВЕТОФОРА 80/20]: Поток задач режь в очередь раздельных промптов (сначала 🟢, потом 🔴). Строго ≤3 файлов и ≤120 строк = 🟢 --green; >3 файлов или сложная логика = 🔴 --red. Перед промптом пиши счётчик: Файлов: X/3.
[РЕВИЗИЯ ИДЕЙ]: Перед реализацией новой идеи проверь реестр фич в кэше, BACKLOG.md и SYMBOLS.md — если скелет уже есть, продолжай от него, а не пиши с нуля.

# SESSION_ROLLING.md — живой журнал (FIFO 10)

> Авто-журнал для эстафеты между чатами. Только последние 10 шагов: свежие сверху, старше 10 удаляются.
> Перед копированием в внешний чат прогоняй через санитайзер (`python core/session_log.py sanitize --in handoff/SESSION_ROLLING.md --out <tmp>`), хоткей `Ctrl+Alt+J` делает это сам.

<!-- session-log:start -->
### 2026-12-10 12:39 | core
- Время: 2026-12-10 12:39
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed
### 2026-12-10 12:39 | core
- Время: 2026-12-10 12:39
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed (no new commit)
### 2026-12-10 12:33 | core
- Время: 2026-12-10 12:33
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed
### 2026-12-10 12:33 | core
- Время: 2026-12-10 12:33
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed (no new commit)
### 2026-12-10 12:33 | core
- Время: 2026-12-10 12:33
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed
### 2026-12-10 12:33 | core
- Время: 2026-12-10 12:33
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed (no new commit)
### 2026-12-10 11:40 | core
- Время: 2026-12-10 11:40
- Проект: core
- Запрос: push: chore: refine traffic light directive and purge private bot mentions
- Итог: test: guard hot cache against private project mentions (a2fe432)
- Файлы: handoff/SESSION_ROLLING.md, tests/test_hot_cache_guard.py
- Статус: pushed (no new commit)
### 2026-12-10 11:39 | core
- Время: 2026-12-10 11:39
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed
### 2026-12-10 11:39 | core
- Время: 2026-12-10 11:39
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed (no new commit)
### 2026-12-10 09:25 | core
- Время: 2026-12-10 09:25
- Проект: core
- Запрос: push: feat: add idea-revision directive to rolling session log header
- Итог: feat: add idea-revision directive to rolling session log header (1111e2d)
- Файлы: core/session_log.py, core/tests/test_traffic_light.py, handoff/SESSION_ROLLING.md
- Статус: pushed
<!-- session-log:end -->
