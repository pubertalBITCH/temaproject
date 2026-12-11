[ДИРЕКТИВА СВЕТОФОРА 80/20]: Поток задач режь в очередь раздельных промптов (Шаг 1/N: сначала 🟢 ≤3 файлов/--green, затем 🔴 --red), сохраняя очередь в BACKLOG.md. В КАЖДЫЙ выдаваемый промпт вставляй строку: «Файлов: X/3 | 💡 Запуск: в чистой вкладке (+)».
[РЕВИЗИЯ ИДЕЙ]: Перед новой идеей проверь реестр фич, BACKLOG.md (с синонимами) и SYMBOLS.md — если скелет есть, продолжай от него. Новые записи в BACKLOG.md сохраняй с 4–5 тегами-синонимами.

# SESSION_ROLLING.md — живой журнал (FIFO 10)

> Авто-журнал для эстафеты между чатами. Только последние 10 шагов: свежие сверху, старше 10 удаляются.
> Перед копированием в внешний чат прогоняй через санитайзер (`python core/session_log.py sanitize --in handoff/SESSION_ROLLING.md --out <tmp>`), хоткей `Ctrl+Alt+J` делает это сам.

<!-- session-log:start -->
### 2026-12-11 18:35 | private-project
- Время: 2026-12-11 18:35
- Проект: private-project
- Запрос: Cleanup: remove test .bak artifacts, ignore *.bak, implement test_voice_button_removal_and_restoration
- Итог: Cleaned test bak files, added *.bak to .gitignore, and implemented full TTS voice button test
- Файлы: projects/private-project/.gitignore,projects/private-project/tests/test_tts_fallback.py
- Статус: SUCCESS
### 2026-12-11 18:23 | core
- Время: 2026-12-11 18:23
- Проект: core
- Запрос: push: fix(core): resolve hot_cache_guard markers and core_tooling tests
- Итог: fix(core): resolve hot_cache_guard markers and core_tooling tests (f5643e6)
- Файлы: BACKLOG.md, README.md, core/deploy.py, core/run_tests.py, core/screenshot.ahk, core/session_log.py (+4)
- Статус: pushed
### 2026-12-11 18:22 | core
- Время: 2026-12-11 18:22
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed
### 2026-12-11 18:22 | core
- Время: 2026-12-11 18:22
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed (no new commit)
### 2026-12-11 18:22 | core
- Время: 2026-12-11 18:22
- Проект: core
- Запрос: fix(core): resolve hot_cache_guard markers and core_tooling tests
- Итог: Masked private markers in BACKLOG/screenshot/session log/sanitizer; fixed deploy syntax, AHK path check, repo map/index privacy expectations, run_tests suite mocking; full runner 3/3 green.
- Файлы: BACKLOG.md,core/screenshot.ahk,core/session_log.py,core/deploy.py,core/run_tests.py,tests/test_core_tooling.py,handoff/SESSION_ROLLING.md
- Статус: tests=3/3 green; commit=pending
### 2026-12-11 18:21 | core
- Время: 2026-12-11 18:21
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed
### 2026-12-11 18:21 | core
- Время: 2026-12-11 18:21
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed (no new commit)
### 2026-12-11 18:21 | core
- Время: 2026-12-11 18:21
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed
### 2026-12-11 18:21 | core
- Время: 2026-12-11 18:21
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed (no new commit)
### 2026-12-11 18:17 | core
- Время: 2026-12-11 18:17
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed
<!-- session-log:end -->
