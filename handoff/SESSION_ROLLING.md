[ДИРЕКТИВА СВЕТОФОРА 80/20]: Поток задач режь в очередь раздельных промптов (Шаг 1/N: сначала 🟢 ≤3 файлов/--green, затем 🔴 --red), сохраняя очередь в BACKLOG.md. В КАЖДЫЙ выдаваемый промпт вставляй строку: «Файлов: X/3 | 💡 Запуск: в чистой вкладке (+)».
[РЕВИЗИЯ ИДЕЙ]: Перед новой идеей проверь реестр фич, BACKLOG.md (с синонимами) и SYMBOLS.md — если скелет есть, продолжай от него. Новые записи в BACKLOG.md сохраняй с 4–5 тегами-синонимами.

# SESSION_ROLLING.md — живой журнал (FIFO 10)

> Авто-журнал для эстафеты между чатами. Только последние 10 шагов: свежие сверху, старше 10 удаляются.
> Перед копированием в внешний чат прогоняй через санитайзер (`python core/session_log.py sanitize --in handoff/SESSION_ROLLING.md --out <tmp>`), хоткей `Ctrl+Alt+J` делает это сам.

<!-- session-log:start -->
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
### 2026-12-14 00:26 | private-project
- Время: 2026-12-14 00:26
- Проект: private-project
- Запрос: Audit billing gifts and video link downloads, add E2E user flows tests
- Итог: Created tests/test_e2e_user_flows.py, verified billing and UTM link parsing, passed pytest
- Файлы: projects/private-project/tests/test_e2e_user_flows.py, BACKLOG.md
- Статус: success
### 2026-12-14 00:25 | core
- Время: 2026-12-14 00:25
- Проект: core
- Запрос: push: Add e2e user flows tests and billing audit
- Итог: Add e2e user flows tests and billing audit (945fd7e)
- Файлы: handoff/SESSION_ROLLING.md
- Статус: pushed
### 2026-12-14 00:24 | core
- Время: 2026-12-14 00:24
- Проект: core
- Запрос: push: Audit billing gifts and video link downloads, add E2E user flows tests
- Итог: Auto-backup: 2026-12-14 00:12 (77054bc)
- Файлы: handoff/SESSION_ROLLING.md
- Статус: pushed (no new commit)
### 2026-12-14 00:06 | core
- Время: 2026-12-14 00:06
- Проект: core
- Запрос: push: Шаг 4/6 Этапа 15: фикс очистки чата, кнопки Проверка и TTS озвучки в private-project
- Итог: Шаг 4/6 Этапа 15: фикс очистки чата, кнопки Проверка и TTS озвучки в private-project (9b39bda)
- Файлы: handoff/SESSION_ROLLING.md
- Статус: pushed
### 2026-12-14 00:05 | private-project
- Время: 2026-12-14 00:05
- Проект: private-project
- Запрос: Фикс /clean без дубля визитки, автоудаление статуса за 5с, правка кнопки Проверка и TTS озвучка
- Итог: Успешно обновлены cleaner.py, keyboards.py, texts.py и тесты в test_tg_recent.py / test_e2e_clean_flow.py (42+1 тестов пройдены)
- Файлы: projects/private-project/src/ui/cleaner.py,projects/private-project/src/texts.py,projects/private-project/src/ui/keyboards.py,projects/private-project/BACKLOG.md
- Статус: success
### 2026-12-13 23:38 | private-project
- Время: 2026-12-13 23:38
- Проект: private-project
- Запрос: Выборочное удаление BYOK-ключей, подтверждение удаления всех, BACKLOG Этап 15
- Итог: Каждый ключ с маской+кнопкой удаления, экран подтверждения, vault.delete_api_key, 6 тестов, 445 passed
- Файлы: src/handlers/ai_handler.py, src/services/vault.py, src/ui/keyboards.py, src/texts.py, tests/test_tg_recent.py, BACKLOG.md
- Статус: done
### 2026-12-13 23:32 | private-project
- Время: 2026-12-13 23:32
- Проект: private-project
- Запрос: Фикс зависания ИИ и пул ключей Gemini при 429
- Итог: Жёсткий дедлайн 20с на цепочку, round-robin пула GEMINI_API_KEYS с cooldown и фолбэком на Groq, 7 регресс-тестов
- Файлы: src/config.py, src/services/gemini_ai.py, tests/test_tg_recent.py, BACKLOG.md
- Статус: done
<!-- session-log:end -->
