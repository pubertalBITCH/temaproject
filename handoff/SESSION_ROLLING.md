[ДИРЕКТИВА СВЕТОФОРА 80/20]: Поток задач режь в очередь раздельных промптов (Шаг 1/N: сначала 🟢 ≤3 файлов/--green, затем 🔴 --red), сохраняя очередь в BACKLOG.md. В КАЖДЫЙ выдаваемый промпт вставляй строку: «Файлов: X/3 | 💡 Запуск: в чистой вкладке (+)».
[РЕВИЗИЯ ИДЕЙ]: Перед новой идеей проверь реестр фич, BACKLOG.md (с синонимами) и SYMBOLS.md — если скелет есть, продолжай от него. Новые записи в BACKLOG.md сохраняй с 4–5 тегами-синонимами.

# SESSION_ROLLING.md — живой журнал (FIFO 10)

> Авто-журнал для эстафеты между чатами. Только последние 10 шагов: свежие сверху, старше 10 удаляются.
> Перед копированием в внешний чат прогоняй через санитайзер (`python core/session_log.py sanitize --in handoff/SESSION_ROLLING.md --out <tmp>`), хоткей `Ctrl+Alt+J` делает это сам.

<!-- session-log:start -->
### 2026-12-11 17:45 | tg_control
- Время: 2026-12-11 17:45
- Проект: tg_control
- Запрос: Step 5/19: UI keyboards and trigger matching for custom prompt templates
- Итог: Added template selection keyboards, texts, and trigger/callback execution in ai_handler.py
- Файлы: projects/tg_control/src/ui/keyboards.py,projects/tg_control/src/handlers/ai_handler.py,projects/tg_control/src/texts.py,BACKLOG.md
- Статус: SUCCESS
### 2026-12-11 17:45 | core
- Время: 2026-12-11 17:45
- Проект: core
- Запрос: push: --help
- Итог: Auto-backup: 2026-12-11 01:12 (42ca430)
- Файлы: handoff/SESSION_ROLLING.md
- Статус: pushed (no new commit)
### 2026-12-11 01:08 | core
- Время: 2026-12-11 01:08
- Проект: core
- Запрос: push: feat(routines): add encrypted custom prompt templates CRUD
- Итог: feat(routines): add encrypted custom prompt templates CRUD (af5f2e2)
- Файлы: BACKLOG.md, handoff/SESSION_ROLLING.md
- Статус: pushed
### 2026-12-11 01:08 | tg_control
- Время: 2026-12-11 01:08
- Проект: tg_control
- Запрос: Step 4/19: encrypted CRUD for custom routine prompt templates
- Итог: Added ENCv1-encrypted custom prompt templates CRUD and presets in user_routines.py with unit tests
- Файлы: projects/tg_control/src/services/user_routines.py,projects/tg_control/src/services/vault.py,projects/tg_control/tests/test_user_routines.py,BACKLOG.md
- Статус: SUCCESS
### 2026-12-11 00:36 | core
- Время: 2026-12-11 00:36
- Проект: core
- Запрос: push: feat(rag): add semantic text chunking and embeddings client
- Итог: feat(rag): add semantic text chunking and embeddings client (05cdad4)
- Файлы: BACKLOG.md, handoff/SESSION_ROLLING.md
- Статус: pushed
### 2026-12-11 00:36 | tg_control
- Время: 2026-12-11 00:36
- Проект: tg_control
- Запрос: Step 3/19: text chunking and embeddings service for semantic RAG
- Итог: Created rag_index.py with semantic chunking, proxy-routed embeddings, and hybrid scoring with unit tests
- Файлы: projects/tg_control/src/services/rag_index.py,projects/tg_control/src/config.py,projects/tg_control/tests/test_rag_index.py,BACKLOG.md
- Статус: SUCCESS
### 2026-12-11 00:21 | core
- Время: 2026-12-11 00:21
- Проект: core
- Запрос: push: feat(ai): add complexity router and soft quota downgrade
- Итог: feat(ai): add complexity router and soft quota downgrade (1332a5e)
- Файлы: BACKLOG.md, handoff/SESSION_ROLLING.md
- Статус: pushed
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
<!-- session-log:end -->
