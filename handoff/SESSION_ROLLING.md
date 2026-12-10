[ДИРЕКТИВА СВЕТОФОРА 80/20]: Поток задач режь в очередь раздельных промптов (Шаг 1/N: сначала 🟢 ≤3 файлов/--green, затем 🔴 --red), сохраняя очередь в BACKLOG.md. В КАЖДЫЙ выдаваемый промпт вставляй строку: «Файлов: X/3 | 💡 Запуск: в чистой вкладке (+)».
[РЕВИЗИЯ ИДЕЙ]: Перед новой идеей проверь реестр фич, BACKLOG.md (с синонимами) и SYMBOLS.md — если скелет есть, продолжай от него. Новые записи в BACKLOG.md сохраняй с 4–5 тегами-синонимами.

# SESSION_ROLLING.md — живой журнал (FIFO 10)

> Авто-журнал для эстафеты между чатами. Только последние 10 шагов: свежие сверху, старше 10 удаляются.
> Перед копированием в внешний чат прогоняй через санитайзер (`python core/session_log.py sanitize --in handoff/SESSION_ROLLING.md --out <tmp>`), хоткей `Ctrl+Alt+J` делает это сам.

<!-- session-log:start -->
### 2026-12-11 00:21 | tg_control
- Время: 2026-12-11 00:21
- Проект: tg_control
- Запрос: Step 2/19: task complexity classifier and soft model downgrade
- Итог: Added complexity routing, quota-based soft downgrade with notice, and token usage recording in gemini_ai.py
- Файлы: projects/tg_control/src/services/gemini_ai.py,projects/tg_control/src/texts.py,projects/tg_control/tests/test_gemini_ai.py,BACKLOG.md
- Статус: SUCCESS
### 2026-12-10 17:46 | core
- Время: 2026-12-10 17:46
- Проект: core
- Запрос: push: feat(billing): add per-user daily and monthly token quota tracking
- Итог: feat(billing): add per-user daily and monthly token quota tracking (0f2400d)
- Файлы: BACKLOG.md, handoff/SESSION_ROLLING.md
- Статус: pushed
### 2026-12-10 17:46 | tg_control
- Время: 2026-12-10 17:46
- Проект: tg_control
- Запрос: Step 1/19: per-user daily and monthly token quota tracking
- Итог: Implemented token/cost usage tracking and Free/Pro quota checks in billing.py with unit tests
- Файлы: projects/tg_control/src/services/billing.py,projects/tg_control/src/config.py,projects/tg_control/tests/test_billing.py,BACKLOG.md
- Статус: SUCCESS
### 2026-12-10 17:38 | core
- Время: 2026-12-10 17:38
- Проект: core
- Запрос: push: docs(backlog): add stages 6-8 and update 19-step 80/20 queue
- Итог: docs(backlog): add stages 6-8 and update 19-step 80/20 queue (a26640d)
- Файлы: BACKLOG.md, handoff/SESSION_ROLLING.md
- Статус: pushed
### 2026-12-10 17:38 | tg_control
- Время: 2026-12-10 17:38
- Проект: tg_control
- Запрос: Add stages 6-8 (TMA, Postgres/Redis, RU payments) to BACKLOG.md
- Итог: Appended stages 6-8 and re-indexed 80/20 traffic light queue to 19 steps (12 green, 7 red)
- Файлы: BACKLOG.md
- Статус: SUCCESS
### 2026-12-10 17:35 | tg_control
- Время: 2026-12-10 17:35
- Проект: tg_control
- Запрос: Add 5 roadmap features to BACKLOG.md
- Итог: Added 5 prioritized features (12 steps) with synonym tags and 80/20 traffic light split
- Файлы: BACKLOG.md
- Статус: SUCCESS
### 2026-12-10 17:27 | tg_control
- Время: 2026-12-10 17:27
- Проект: tg_control
- Запрос: Дополнить projects/tg_control/BACKLOG.md оставшимися задачами бета-теста и пуш в tg_control
- Итог: Успешно добавлено 7 пунктов в BACKLOG.md и отправлено в приватный репозиторий tg_control
- Файлы: projects/tg_control/BACKLOG.md
- Статус: success
### 2026-12-10 17:22 | tg_control
- Время: 2026-12-10 17:22
- Проект: tg_control
- Запрос: Создать BACKLOG.md и обновить BOT_CONTEXT.md директивами и реестром фич
- Итог: Создан BACKLOG.md, обновлен BOT_CONTEXT.md, запушено в origin/main
- Файлы: projects/tg_control/BACKLOG.md, projects/tg_control/BOT_CONTEXT.md
- Статус: success
### 2026-12-10 14:12 | core
- Время: 2026-12-10 14:12
- Проект: core
- Запрос: Update README.md text to exact v1.0.0 specification on main and merge to dev
- Итог: Successfully updated README.md, pushed via core/push.py --green, merged to dev and pushed.
- Файлы: README.md
- Статус: SUCCESS
### 2026-12-10 14:11 | core
- Время: 2026-12-10 14:11
- Проект: core
- Запрос: push: docs: set exact v1.0.0 README text
- Итог: docs: set exact v1.0.0 README text (caf98a4)
- Файлы: README.md
- Статус: pushed
<!-- session-log:end -->
