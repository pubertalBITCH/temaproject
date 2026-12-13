[ДИРЕКТИВА СВЕТОФОРА 80/20]: Поток задач режь в очередь раздельных промптов (Шаг 1/N: сначала 🟢 ≤3 файлов/--green, затем 🔴 --red), сохраняя очередь в BACKLOG.md. В КАЖДЫЙ выдаваемый промпт вставляй строку: «Файлов: X/3 | 💡 Запуск: в чистой вкладке (+)».
[РЕВИЗИЯ ИДЕЙ]: Перед новой идеей проверь реестр фич, BACKLOG.md (с синонимами) и SYMBOLS.md — если скелет есть, продолжай от него. Новые записи в BACKLOG.md сохраняй с 4–5 тегами-синонимами.

# SESSION_ROLLING.md — живой журнал (FIFO 10)

> Авто-журнал для эстафеты между чатами. Только последние 10 шагов: свежие сверху, старше 10 удаляются.
> Перед копированием в внешний чат прогоняй через санитайзер (`python core/session_log.py sanitize --in handoff/SESSION_ROLLING.md --out <tmp>`), хоткей `Ctrl+Alt+J` делает это сам.

<!-- session-log:start -->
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
### 2026-12-13 11:43 | private-project
- Время: 2026-12-13 11:43
- Проект: private-project
- Запрос: Этап 15 шаг 1/5: фикс 5x видео + atempo + удаление ссылки
- Итог: change_video_speed: setpts + atempo-каскад + проверка аудио, libx264/fast; удаление исходной ссылки после отправки видео; 6 тестов, 422 OK
- Файлы: src/services/media_tools.py, src/handlers/media_handler.py, tests/test_tg_recent.py, BACKLOG.md
- Статус: ok
### 2026-12-13 11:37 | private-project
- Время: 2026-12-13 11:37
- Проект: private-project
- Запрос: Проверка VPS после ночи + фиксация очереди в BACKLOG
- Итог: container healthy (образ 04:11 МСК), open_errors пуст, бэкап 03:00 МСК ещё 403 на старом образе; BACKLOG дополнен этапами 14-17
- Файлы: BACKLOG.md
- Статус: ok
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
<!-- session-log:end -->
