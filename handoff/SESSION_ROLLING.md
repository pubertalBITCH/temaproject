[ДИРЕКТИВА СВЕТОФОРА 80/20]: Поток задач режь в очередь раздельных промптов (Шаг 1/N: сначала 🟢 ≤3 файлов/--green, затем 🔴 --red), сохраняя очередь в BACKLOG.md. В КАЖДЫЙ выдаваемый промпт вставляй строку: «Файлов: X/3 | 💡 Запуск: в чистой вкладке (+)».
[РЕВИЗИЯ ИДЕЙ]: Перед новой идеей проверь реестр фич, BACKLOG.md (с синонимами) и SYMBOLS.md — если скелет есть, продолжай от него. Новые записи в BACKLOG.md сохраняй с 4–5 тегами-синонимами.

# SESSION_ROLLING.md — живой журнал (FIFO 10)

> Авто-журнал для эстафеты между чатами. Только последние 10 шагов: свежие сверху, старше 10 удаляются.
> Перед копированием в внешний чат прогоняй через санитайзер (`python core/session_log.py sanitize --in handoff/SESSION_ROLLING.md --out <tmp>`), хоткей `Ctrl+Alt+J` делает это сам.

<!-- session-log:start -->
### 2026-12-13 03:16 | private-project
- Время: 2026-12-13 03:16
- Проект: private-project
- Запрос: Яндекс.Диск 403 при ночном бэкапе: диагностика и фикс
- Итог: Причина: токен со скоупом папки приложения, код писал в disk:/ → 403 ForbiddenError. Путь переведён на app:/ (config.YANDEX_BACKUP_ROOT=app:), добавлен безопасный лог error/description/message из тела 403, причина в с...
- Файлы: projects/private-project/src/services/cloud_backup.py, src/config.py, tests/test_tg_recent.py, BACKLOG.md
- Статус: done
### 2026-12-13 03:13 | private-project
- Время: 2026-12-13 03:13
- Проект: private-project
- Запрос: Этап 13: фикс Groq 404 и ключей Gemini AQ.
- Итог: Groq default openai/gpt-oss-20b; Gemini AQ.* в KEY_RE/detect/mask; тесты 419 passed; очередь в BACKLOG
- Файлы: services/gemini_ai.py, services/vault.py, config.py, tests/test_tg_recent.py, BACKLOG.md
- Статус: ok
### 2026-12-13 03:09 | private-project
- Время: 2026-12-13 03:09
- Проект: private-project
- Запрос: Этап 12 Шаг 3/3: фулл-чекап модулей @private-project_work_bot на VPS
- Итог: 415 passed/1 skip; polling+notify+vault+TTS OK; нюансы: Groq 404, Gemini AQ-ключ, Яндекс 403, фоновый поток pytest
- Файлы: BACKLOG.md
- Статус: ok
### 2026-12-13 03:02 | private-project
- Время: 2026-12-13 03:02
- Проект: private-project
- Запрос: Шаг 2/3: фикс IPv6 DNS на VPS, очистка open_errors
- Итог: resolv.conf+netplan -> IPv4 DNS ***SECRET***/***SECRET*** (бэкапы .bak.20261213), open_errors архивирован и обнулён, egress 200, контейнер healthy
- Файлы: BACKLOG.md, VPS /etc/resolv.conf, /etc/netplan/99-virt-eth0.yaml, /opt/private-project/notes/open_errors.json
- Статус: ok
### 2026-12-13 02:18 | core
- Время: 2026-12-13 02:18
- Проект: core
- Запрос: push: fix(ahk): read ahk_local.ini via A_ScriptDir UTF-8
- Итог: fix(ahk): read ahk_local.ini via A_ScriptDir UTF-8 (a0a0286)
- Файлы: core/screenshot.ahk, handoff/SESSION_ROLLING.md
- Статус: pushed
### 2026-12-13 02:15 | core
- Время: 2026-12-13 02:15
- Проект: core
- Запрос: push: fix(ahk): load private context path from gitignored local config
- Итог: fix(ahk): load private context path from gitignored local config (8f11cb2)
- Файлы: .gitignore, core/screenshot.ahk
- Статус: pushed
### 2026-12-13 02:11 | private-project
- Время: 2026-12-13 02:11
- Проект: private-project
- Запрос: Диагностика private-project-bot на VPS
- Итог: Контейнер жив, токен TELEGRAM_BOT_TOKEN валиден, polling активен; в open_errors.json 401 x6228 и обрыв прокси; прямой egress в контейнере падает (IPv6-only DNS, errno 99)
- Файлы: -
- Статус: ok
### 2026-12-11 21:27 | core
- Время: 2026-12-11 21:27
- Проект: core
- Запрос: push: feat(security): enforce fail-closed owner check, clean deploy diff, save R&D stages 9-11
- Итог: feat(security): enforce fail-closed owner check, clean deploy diff, save R&D stages 9-11 (a22959a)
- Файлы: BACKLOG.md, handoff/SESSION_ROLLING.md
- Статус: pushed
### 2026-12-11 21:26 | private-project
- Время: 2026-12-11 21:26
- Проект: private-project
- Запрос: Enforce fail-closed owner check, clean deploy diff, save R&D stages 9-11 in BACKLOG
- Итог: Passed unit tests for fail-closed owner validation, verified clean git status, added R&D stages 9-11 in BACKLOG.md
- Файлы: projects/private-project/src/handlers/pc_handler.py,projects/private-project/tests/test_private-project.py,BACKLOG.md
- Статус: success
### 2026-12-11 19:11 | private-project
- Время: 2026-12-11 19:11
- Проект: private-project
- Запрос: Проверка VPS ***SECRET*** и деплой свежего кода private-project
- Итог: gost-socks5 inactive/disabled; cron 0 9 */3 (12:00 МСК) + очередь pending_alerts пуста; BOT_TOKEN -> 401 Unauthorized (невалиден с 09.12, тот же во всех .env); код VPS был на 9 файлов позади origin/main (7030b26), без...
- Файлы: src/* (VPS), /etc/private-project/secrets.env, docker-compose.yml
- Статус: partial: код обновлён, бот ждёт валидный BOT_TOKEN
<!-- session-log:end -->
