[ДИРЕКТИВА СВЕТОФОРА 80/20]: Никогда не смешивай 🟢 мелкие правки (≤3 файлов) и 🔴 сложные задачи в один промпт для агента. Всегда дели ответ на отдельные изолированные промпты с флагами --green или --red для core/push.py.

# SESSION_ROLLING.md — живой журнал (FIFO 10)

> Авто-журнал для эстафеты между чатами. Только последние 10 шагов: свежие сверху, старше 10 удаляются.
> Перед копированием в внешний чат прогоняй через санитайзер (`python core/session_log.py sanitize --in handoff/SESSION_ROLLING.md --out <tmp>`), хоткей `Ctrl+Alt+J` делает это сам.

<!-- session-log:start -->
### 2026-12-10 09:11 | core
- Время: 2026-12-10 09:11
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed
### 2026-12-10 09:11 | core
- Время: 2026-12-10 09:11
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed (no new commit)
### 2026-12-10 09:11 | core
- Время: 2026-12-10 09:11
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed
### 2026-12-10 09:11 | core
- Время: 2026-12-10 09:11
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed (no new commit)
### 2026-12-10 08:58 | core
- Время: 2026-12-10 08:58
- Проект: core
- Запрос: push: test: add end-to-end user journey tests
- Итог: test: add end-to-end user journey tests (5a3a387)
- Файлы: handoff/SESSION_ROLLING.md
- Статус: pushed
### 2026-12-10 08:57 | core
- Время: 2026-12-10 08:57
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed (no new commit)
### 2026-12-10 08:57 | tg_control
- Время: 2026-12-10 08:57
- Проект: tg_control
- Запрос: E2E user journey tests (trial, voice->ENCv1 vault, TTS, /routine)
- Итог: Added 4 end-to-end tests in projects/tg_control/tests/test_e2e_user_journeys.py; pytest target file: 4 passed.
- Файлы: projects/tg_control/tests/test_e2e_user_journeys.py
- Статус: ok
### 2026-12-09 21:08 | downloads_cleaner
- Время: 2026-12-09 21:08
- Проект: downloads_cleaner
- Запрос: Проверка безопасности репозитория downloads_cleaner
- Итог: Проверены файлы и история, секретов и личных путей нет, тесты пройдены, сделан green-пуш
- Файлы: projects/downloads_cleaner/*
- Статус: OK
### 2026-12-09 21:08 | core
- Время: 2026-12-09 21:08
- Проект: core
- Запрос: push: chore: security check for downloads_cleaner
- Итог: chore: security check for downloads_cleaner (69bb15b)
- Файлы: handoff/SESSION_ROLLING.md
- Статус: pushed
### 2026-12-09 21:02 | core
- Время: 2026-12-09 21:02
- Проект: core
- Запрос: push: chore: include 80/20 traffic light directive in new_project template
- Итог: chore: include 80/20 traffic light directive in new_project template (489ca1b)
- Файлы: core/new_project.py, handoff/SESSION_ROLLING.md, tests/test_core_tooling.py
- Статус: pushed
<!-- session-log:end -->
