[ДИРЕКТИВА СВЕТОФОРА 80/20]: Поток задач режь в очередь раздельных промптов (Шаг 1/N: сначала 🟢 ≤3 файлов/--green, затем 🔴 --red), сохраняя очередь в BACKLOG.md. В КАЖДЫЙ выдаваемый промпт вставляй строку: «Файлов: X/3 | 💡 Запуск: в чистой вкладке (+)».
[РЕВИЗИЯ ИДЕЙ]: Перед новой идеей проверь реестр фич, BACKLOG.md (с синонимами) и SYMBOLS.md — если скелет есть, продолжай от него. Новые записи в BACKLOG.md сохраняй с 4–5 тегами-синонимами.

# SESSION_ROLLING.md — живой журнал (FIFO 10)

> Авто-журнал для эстафеты между чатами. Только последние 10 шагов: свежие сверху, старше 10 удаляются.
> Перед копированием в внешний чат прогоняй через санитайзер (`python core/session_log.py sanitize --in handoff/SESSION_ROLLING.md --out <tmp>`), хоткей `Ctrl+Alt+J` делает это сам.

<!-- session-log:start -->
### 2026-12-14 18:42 | core
- Время: 2026-12-14 18:42
- Проект: core
- Запрос: push: feat: auto 3-level security scan for all incoming files
- Итог: Auto-backup: 2026-12-14 18:42 (c42bbe7)
- Файлы: handoff/SESSION_ROLLING.md
- Статус: pushed (no new commit)
### 2026-12-14 18:39 | core
- Время: 2026-12-14 18:39
- Проект: core
- Запрос: push: mark этап 14 шаг 2 as done in BACKLOG.md
- Итог: mark этап 14 шаг 2 as done in BACKLOG.md (a960560)
- Файлы: BACKLOG.md, handoff/SESSION_ROLLING.md
- Статус: pushed
### 2026-12-14 18:34 | core
- Время: 2026-12-14 18:34
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed
### 2026-12-14 18:34 | core
- Время: 2026-12-14 18:34
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed (no new commit)
### 2026-12-14 18:32 | core
- Время: 2026-12-14 18:32
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed
### 2026-12-14 18:32 | core
- Время: 2026-12-14 18:32
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed (no new commit)
### 2026-12-14 18:26 | private-project
- Время: 2026-12-14 18:26
- Проект: private-project
- Запрос: Sync src/ to VPS ***SECRET*** and restart container
- Итог: Synced projects/private-project/src to /opt/private-project/src, restarted private-project service, verified healthy status
- Файлы: projects/private-project/src/*
- Статус: success
### 2026-12-14 18:23 | private-project
- Время: 2026-12-14 18:23
- Проект: private-project
- Запрос: Фикс воронки, /report, 32-байтного ключа, ошибок selftest и текстов #ERR
- Итог: Успешно исправлены метрики воронки без owner_id, HTML-теги /report и заголовок ВЕКТОР, снято падение vault на произвольных base64/строковых ключах и selftest на reminder tzinfo/gemini. Добавлен скрывающийся демо-приме...
- Файлы: src/services/funnel_stats.py, src/handlers/stats_handler.py, src/services/vault.py, src/services/selftest.py, src/services/calendar_ics.py, src/bot.py, src/ui/keyboards.py
- Статус: SUCCESS
### 2026-12-14 18:23 | core
- Время: 2026-12-14 18:23
- Проект: core
- Запрос: push: fix #ERR-6496/#ERR-7236 and funnel owner metrics /selftest PASS
- Итог: fix #ERR-6496/#ERR-7236 and funnel owner metrics /selftest PASS (2e78637)
- Файлы: handoff/SESSION_ROLLING.md
- Статус: pushed
### 2026-12-14 18:21 | core
- Время: 2026-12-14 18:21
- Проект: core
- Запрос: push: docs: add Release v1.2 GitHub R&D radar and Autopilot Snake to BACKLOG.md
- Итог: docs: add Release v1.2 GitHub R&D radar and Autopilot Snake to BACKLOG.md (8907418)
- Файлы: BACKLOG.md, handoff/SESSION_ROLLING.md
- Статус: pushed
<!-- session-log:end -->
