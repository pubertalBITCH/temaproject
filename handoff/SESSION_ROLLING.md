[ДИРЕКТИВА СВЕТОФОРА 80/20]: Поток задач режь в очередь раздельных промптов (Шаг 1/N: сначала 🟢 ≤3 файлов/--green, затем 🔴 --red), сохраняя очередь в BACKLOG.md. В КАЖДЫЙ выдаваемый промпт вставляй строку: «Файлов: X/3 | 💡 Запуск: в чистой вкладке (+)».
[РЕВИЗИЯ ИДЕЙ]: Перед новой идеей проверь реестр фич, BACKLOG.md (с синонимами) и SYMBOLS.md — если скелет есть, продолжай от него. Новые записи в BACKLOG.md сохраняй с 4–5 тегами-синонимами.

# SESSION_ROLLING.md — живой журнал (FIFO 10)

> Авто-журнал для эстафеты между чатами. Только последние 10 шагов: свежие сверху, старше 10 удаляются.
> Перед копированием в внешний чат прогоняй через санитайзер (`python core/session_log.py sanitize --in handoff/SESSION_ROLLING.md --out <tmp>`), хоткей `Ctrl+Alt+J` делает это сам.

<!-- session-log:start -->
### 2026-12-14 17:31 | private-project
- Время: 2026-12-14 17:31
- Проект: private-project
- Запрос: Монтирование ./src в контейнер private-project-bot на VPS
- Итог: Успешно добавлен bind-mount директории src, контейнер перезапущен, health status healthy, файлы funnel_stats.py и welcome_try_10 успешно подтверждены внутри контейнера.
- Файлы: projects/private-project/src/, docker-compose.yml
- Статус: SUCCESS
### 2026-12-14 17:26 | private-project
- Время: 2026-12-14 17:26
- Проект: private-project
- Запрос: Выгрузка свежего кода private-project/src на VPS ***SECRET*** и пересборка Docker
- Итог: Успешно скопирован src на VPS, пересобран образ без кэша, контейнер запущен и здоров (healthy).
- Файлы: projects/private-project/src/
- Статус: SUCCESS
### 2026-12-14 16:41 | private-project
- Время: 2026-12-14 16:41
- Проект: private-project
- Запрос: Проверка статуса Шага 3/3 Этапа 14 и деплой на VPS
- Итог: Проверен git status, образ private-project-bot на VPS и отметка в BACKLOG.md
- Файлы: BACKLOG.md
- Статус: SUCCESS
### 2026-12-14 16:41 | core
- Время: 2026-12-14 16:41
- Проект: core
- Запрос: push: chore: mark Step 3/3 of Stage 14 completed in BACKLOG.md
- Итог: chore: mark Step 3/3 of Stage 14 completed in BACKLOG.md (2fa28f9)
- Файлы: BACKLOG.md, handoff/SESSION_ROLLING.md
- Статус: pushed
### 2026-12-14 16:21 | core
- Время: 2026-12-14 16:21
- Проект: core
- Запрос: push: private-project: update welcome card & ready for vps deploy
- Итог: Auto-backup: 2026-12-14 14:12 (c5c76fb)
- Файлы: handoff/SESSION_ROLLING.md
- Статус: pushed (no new commit)
### 2026-12-14 14:10 | core
- Время: 2026-12-14 14:10
- Проект: core
- Запрос: push: private-project: update /start welcome card (demo/send-own buttons) + test
- Итог: SESSION_ROLLING: шаг Этап 14 1/3 (91145c1)
- Файлы: handoff/SESSION_ROLLING.md
- Статус: pushed (no new commit)
### 2026-12-14 13:44 | core
- Время: 2026-12-14 13:44
- Проект: core
- Запрос: push: Этап 14 шаг 1/3: аналитика воронки, /stats и /report, ритм +5/+5/+4 для всех тарифов
- Итог: Этап 14 шаг 1/3: аналитика воронки, /stats и /report, ритм +5/+5/+4 для всех тарифов (6eda725)
- Файлы: BACKLOG.md, handoff/SESSION_ROLLING.md
- Статус: pushed
### 2026-12-14 13:44 | private-project
- Время: 2026-12-14 13:44
- Проект: private-project
- Запрос: Этап 14 шаг 1/3: аналитика воронки, /stats, /report
- Итог: funnel_stats: 7-дневный ритм +5/+5/+4 для всех тарифов (trial и Pro), 6 маркеров, отчёт владельцу; тесты в test_tg_recent.py
- Файлы: src/services/funnel_stats.py, src/handlers/stats_handler.py, src/handlers/start_handler.py, src/handlers/ai_handler.py, src/handlers/media_handler.py, src/handlers/billing_handler.py, src/ui/cleaner.py, tests/test_tg_recent.py, BACKLOG.md
- Статус: done
### 2026-12-14 01:00 | private-project
- Время: 2026-12-14 01:00
- Проект: private-project
- Запрос: Редизайн алертов ВЕКТОР, Discord, чистый пинг, Статус сервера и закрытие Этапа 15
- Итог: Успешно обновлены тексты, статус сервера, алерты и Discord webhook, тесты прошли.
- Файлы: projects/private-project/src/pc.py, projects/private-project/src/handlers/pc_handler.py, projects/private-project/src/services/alerts.py, BACKLOG.md
- Статус: success
### 2026-12-14 01:00 | core
- Время: 2026-12-14 01:00
- Проект: core
- Запрос: push: Ред. КОСМОДРОМ->ВЕКТОР, объединение алертов, Discord, чистый пинг, статус сервера (БД/логи/бэкап/прокси) и закрытие Этапа 15
- Итог: Ред. КОСМОДРОМ->ВЕКТОР, объединение алертов, Discord, чистый пинг, статус сервера (БД/логи/бэкап/прокси) и закрытие Этапа 15 (bff063f)
- Файлы: BACKLOG.md
- Статус: pushed
<!-- session-log:end -->
