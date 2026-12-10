[ДИРЕКТИВА СВЕТОФОРА 80/20]: Поток задач режь в очередь раздельных промптов (сначала 🟢, потом 🔴). Строго ≤3 файлов и ≤120 строк = 🟢 --green; >3 файлов или сложная логика = 🔴 --red. Перед промптом пиши счётчик: Файлов: X/3.
[РЕВИЗИЯ ИДЕЙ]: Перед реализацией новой идеи проверь реестр фич в кэше, BACKLOG.md и SYMBOLS.md — если скелет уже есть, продолжай от него, а не пиши с нуля.

# SESSION_ROLLING.md — живой журнал (FIFO 10)

> Авто-журнал для эстафеты между чатами. Только последние 10 шагов: свежие сверху, старше 10 удаляются.
> Перед копированием в внешний чат прогоняй через санитайзер (`python core/session_log.py sanitize --in handoff/SESSION_ROLLING.md --out <tmp>`), хоткей `Ctrl+Alt+J` делает это сам.

<!-- session-log:start -->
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
### 2026-12-10 09:19 | core
- Время: 2026-12-10 09:19
- Проект: core
- Запрос: push: feat: add optional server watchdog and proxy templates
- Итог: feat: add optional server watchdog and proxy templates (a5a3206)
- Файлы: README.md, handoff/SESSION_ROLLING.md, templates/server/.env.example, templates/server/README.md, templates/server/setup-iptables-dnat.sh, templates/server/socat-optimized.sh (+3)
- Статус: pushed
### 2026-12-10 09:17 | core
- Время: 2026-12-10 09:17
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed
### 2026-12-10 09:17 | core
- Время: 2026-12-10 09:17
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed (no new commit)
### 2026-12-10 09:12 | core
- Время: 2026-12-10 09:12
- Проект: core
- Запрос: Вечная память идей: BACKLOG.md, регресс-E2E шаблон, защита шапки кэша и совет при --red
- Итог: new_project.py генерирует BACKLOG.md и tests/test_regression_e2e.py, директивы [РЕВИЗИЯ ИДЕЙ] в шаблоне и hot cache, guard-тесты, hint в push.py; full run: core OK, cleaner OK, профильный проект 2 env-падения (edge_tts/order)
- Файлы: core/new_project.py, core/push.py, tests/test_core_tooling.py, tests/test_hot_cache_guard.py, handoff/PROJECT_CONTEXT.md, README.md
- Статус: pushed
### 2026-12-10 09:12 | core
- Время: 2026-12-10 09:12
- Проект: core
- Запрос: push: feat: add BACKLOG.md, regression E2E template and protected cache directives
- Итог: Auto-backup: 2026-12-10 09:12 (936cc64)
- Файлы: README.md, core/new_project.py, core/push.py, handoff/PROJECT_CONTEXT.md, handoff/SESSION_ROLLING.md, tests/test_core_tooling.py (+1)
- Статус: pushed (no new commit)
### 2026-12-10 09:11 | core
- Время: 2026-12-10 09:11
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed
<!-- session-log:end -->
