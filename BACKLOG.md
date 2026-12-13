# BACKLOG.md — Очередь развития и инициатив (Космодром)

Директива Светофора 80/20: задачи разбиты на шаги (сначала 🟢 ≤3 файлов/--green, затем 🔴 --red).

## Общий реестр инициатив

### Этап 1 [КРИТИЧЕСКИЙ]: Умный роутер моделей + контроль квот и антиабьюз (Rate Limiting)
- **Теги:** `#router`, `#quota`, `#rate-limit`, `#billing`, `#tokens`
- **Скелет в коде:** `services/gemini_ai.py`, `services/billing.py`, `handlers/billing_handler.py`
- **Суть и архитектура:** Точный учёт расхода токенов и стоимости запросов на `user_id` за сутки и месяц. Классификатор сложности задачи (простой вопрос → дешёвая быстрая модель; длинный документ/глубокий анализ → флагман в пределах квоты или для Pro). Мягкий даунгрейд модели при исчерпании дневного лимита с уведомлением без падения в ошибку. Защита бюджета ($20/мес OpenRouter и лимиты Gemini/Groq).
- **Очередь:**
  - [x] Шаг 1/12 🟢 Учёт токенов и дневных/месячных лимитов на `user_id` (`services/billing.py`, `config.py`, `tests/test_billing.py`)
  - [x] Шаг 2/12 🟢 Классификатор сложности запроса + мягкий даунгрейд модели с уведомлением в UI (`services/gemini_ai.py`, `texts.py`, `tests/test_gemini_ai.py`)

### Этап 2 [ВЫСОКИЙ]: Полноценный семантический RAG (векторный поиск по базе знаний)
- **Теги:** `#rag`, `#embeddings`, `#vector-search`, `#memory`, `#knowledge-base`
- **Скелет в коде:** `services/vault.py`, `handlers/notes_handler.py`, `handlers/pipeline_handler.py`, `services/daily_analytics.py`
- **Суть и архитектура:** Переход от выборки заметок за 24 часа к семантическому поиску по всей истории заметок, расшифрованных созвонов и документов. Нарезка на чанки при сохранении, генерация эмбеддингов через SOCKS5-прокси (Финляндия), локальный векторный индекс (sqlite-vss / Qdrant) с совместимостью с шифрованием `ENCv1`, гибридный поиск (точные слова + близость по смыслу) перед отправкой в LLM.
- **Очередь:**
  - [x] Шаг 3/12 🟢 Чанкинг текстов/документов и генерация эмбеддингов через прокси (`services/rag_index.py`, `config.py`, `tests/test_rag_index.py`)
  - [ ] Шаг 9/12 🔴 Локальное векторное хранилище с шифрованием `ENCv1` и гибридный поиск в контексте ИИ (`services/rag_index.py`, `services/vault.py`, `handlers/notes_handler.py`, `services/gemini_ai.py`, `tests/...`)

### Этап 3 [ВЫСОКИЙ]: Конструктор пользовательских сценариев и шаблонов для рутины
- **Теги:** `#routines`, `#templates`, `#custom-prompts`, `#workflows`, `#automation`
- **Скелет в коде:** `services/user_routines.py`, `handlers/projects_handler.py`, `ui/keyboards.py`
- **Суть и архитектура:** Инструмент создания, настройки и запуска пользовательских промпт-шаблонов под регулярные задачи (например, «Разбор планёрки»: 1. Решения, 2. Задачи с дедлайнами, 3. Риски). Хранение в БД (`user_id`, название, системная инструкция, формат вывода) в `ENCv1`, запуск через меню/кнопку или автоопределение намерения при отправке голоса/текста/файла.
- **Очередь:**
  - [x] Шаг 4/12 🟢 CRUD пользовательских промпт-шаблонов с шифрованием `ENCv1` (`services/user_routines.py`, `services/vault.py`, `tests/test_user_routines.py`)
  - [ ] Шаг 5/12 🟢 Кнопки запуска шаблонов и распознавание триггеров при обработке голоса/текста (`ui/keyboards.py`, `handlers/ai_handler.py`, `texts.py`)

### Этап 4 [ВЫСОКИЙ / ВИРАЛЬНЫЙ]: ИИ-рентген (проверка фото, документов и видео на фейки и монтаж)
- **Теги:** `#deepfake`, `#xray`, `#forensics`, `#anti-fraud`, `#verification`
- **Скелет в коде:** `handlers/security_handler.py`, `services/security_scanner.py`, `services/media_tools.py`
- **Суть и архитектура:** Инструмент внутри раздела «Проверка» для детекции ИИ-генерации, фотошопа и дипфейков. Волна 1 (фото/документы, бесплатно в рамках лимитов): локальный разбор EXIF / C2PA / следов редакторов + оценка визуальных артефактов через Vision-модель на OpenRouter / Sightengine. Волна 2 (видео, только тариф Pro): нарезка 5 ключевых кадров через локальный `ffmpeg` + прогон через Vision-детектор.
- **Очередь:**
  - [ ] Шаг 6/12 🟢 Волна 1 (часть 1): локальный парсер метаданных EXIF / C2PA / следов редакторов (`services/security_scanner.py`, `services/media_tools.py`, `tests/test_security_scanner.py`)
  - [ ] Шаг 7/12 🟢 Волна 1 (часть 2): Vision-оценка артефактов для фото и документов в разделе «Проверка» (`handlers/security_handler.py`, `services/gemini_ai.py`, `texts.py`)
  - [ ] Шаг 10/12 🔴 Волна 2 (Pro): нарезка 5 кадров видео через `ffmpeg` + пакетная Vision-проверка и гейтинг по подписке Pro (`services/media_tools.py`, `services/security_scanner.py`, `handlers/security_handler.py`, `services/billing.py`, `tests/...`)

### Этап 5 [СРЕДНИЙ]: Живая двусторонняя синхронизация с календарями (Google / Яндекс)
- **Теги:** `#calendar`, `#oauth`, `#sync`, `#schedule`, `#tool-calling`
- **Скелет в коде:** `services/calendar_ics.py`, `services/briefing.py`, `services/vault.py`
- **Суть и архитектура:** Замена ручного экспорта `.ics` на двустороннюю OAuth-интеграцию: бот видит расписание и сам создаёт/переносит встречи. Подключение домена и SSL на VPS для OAuth-коллбэков, хранение `access_token` и `refresh_token` в `ENCv1`, Tool Calling для ИИ («проверить слоты», «создать событие», «перенести встречу») и интеграция с утренним брифингом (09:00).
- **Очередь:**
  - [ ] Шаг 8/12 🟢 Шифрованное хранение OAuth-токенов (`ENCv1`) и клиент API календарей (`services/calendar_sync.py`, `services/vault.py`, `tests/test_calendar_sync.py`)
  - [ ] Шаг 11/12 🔴 Поднятие OAuth-коллбэка с доменом/SSL и привязка аккаунтов в меню (`notify_server.py`, `config.py`, `handlers/start_handler.py`, `ui/keyboards.py`, `tests/...`)
  - [ ] Шаг 12/12 🔴 Tool Calling ИИ для управления встречами + инъекция расписания в утренний брифинг (`services/gemini_ai.py`, `services/calendar_sync.py`, `services/briefing.py`, `handlers/ai_handler.py`, `tests/...`)


### Этап 12 [КРИТИЧЕСКИЙ]: VPS tg_control — сеть/прокси/healthcheck (инцидент 401 x6228)
- **Теги:** `#vps` `#network` `#proxy` `#ipv6` `#healthcheck`
- **Скелет в коде:** `projects/tg_control/deploy/`, `projects/tg_control/src/`, VPS `/etc/resolv.conf`, `docker-compose.yml`, systemd `gost-socks5.service`
- **Суть и архитектура:** Восстановить стабильный исходящий канал tg-control-bot на VPS (Москва). Устранить причину 401/polling-штормов и обрывов: прямой egress из контейнера недоступен, DNS отдаёт AAAA при отключённом IPv6, локальный gost-socks5 выключен (disabled/inactive), контейнер работает в `network_mode: host` с прокси на финский SOCKS5. Нормализовать DNS/маршрутизацию, прокси-цепочку и очистить хвост ошибок.
- **Очередь:**
  - [x] Шаг 1/3 🟢 Диагностика (SSH, только чтение): собрана картина сети/прокси/логов, зафиксирована в BACKLOG.
  - [x] Шаг 2/3 🟢 Фикс сети/прокси и очистка `notes/open_errors.json`: выполнено 13.12.2026 — `netplan` (`99-virt-eth0.yaml`) и `/etc/resolv.conf` переведены на IPv4 DNS `77.88.8.8/77.88.8.1` (бэкапы `.bak.20261213*`), systemd-resolved/cloud-init не перезаписывают; egress через финский SOCKS5 подтверждён (Telegram API 200); старый `open_errors.json` сохранён как `open_errors.archive_20261213.json`, файл обнулён (`{"errors": {}, "next_id": 10, "last_digest": 0}`); контейнер `healthy`, `restart: unless-stopped`, новых ошибок в логах нет.
  - [x] Шаг 3/3 🔴 Фулл-чекап всех модулей бота после фикса (13.12.2026): регресс `projects/tg_control` — **415 passed, 1 skipped, 58 subtests** (skip: `test_backup_fixes.py:145`, сеть); polling `getMe=200`, webhook пуст, pending=0; notify-мост 8765 жив, healthcheck контейнера `healthy` (ExitCode 0); ENCv1 roundtrip + изоляция `user_id` OK; TTS edge-tts→ffmpeg(opus/OGG) OK; `notes/open_errors.json` = `"errors": {}`; traceback'ов и ERROR в логах с 23:13 UTC нет. Найдены нюансы: Groq default `llama-3.3-70b-versatile` → HTTP 404 (доступны `openai/gpt-oss-20b/120b`), новый Gemini-ключ `AQ.` не распознаётся `KEY_RE`/`detect_key_provider` (BYOK), `Яндекс.Диск` 403 (PUT/GET в 03:00 МСК), после pytest остаётся фоновый поток media-handler с latin-1 traceback. Требуют отдельных шагов доработки.

### Этап 13 [ВЫСОКИЙ]: Яндекс.Диск 403 ForbiddenError при ночном бэкапе
- **Теги:** `#backup` `#yandex-disk` `#403` `#oauth-scope` `#app-folder`
- **Скелет в коде:** `projects/tg_control/src/services/cloud_backup.py`, `src/config.py`, `tests/test_tg_recent.py`
- **Суть:** Ночной бэкап `data/` в 03:00 МСК падал с HTTP 403 на `/resources/upload` и PUT. Read-only проба на VPS (`tg-control-bot`, токен не выводился) дала точный диагноз: **`403 ForbiddenError: Доступ запрещён. Возможно, у приложения недостаточно прав`** на `GET /v1/disk/` и `disk:/tg_control_backups`, при этом `app:/` отдаёт `disk:/Приложения/VektorBackup` (200). Токен выпущен со скоупом **папки приложения** (`cloud_api:disk.app_folder`) + `cloud_api:disk.write`, а код писал в `disk:/tg_control_backups` (корень Диска) — отсюда 403. Перевыпуск токена не нужен.
- **Очередь:**
  - [x] Шаг 1/3 🟢 Диагностика (SSH, read-only): `GET /v1/disk/` → 403 `ForbiddenError`, `resources?path=app:/` → 200 `VektorBackup`, `resources?path=disk:/tg_control_backups` → 403, upload-href `app:/…` → 200, `disk:/…` → 403. Причина подтверждена: путь, а не токен.
  - [x] Шаг 2/3 🟢 Фикс пути + логирование тела ошибки (13.12.2026): в `cloud_backup.py` добавлены `_yandex_folder()` / `_yandex_remote_path()` — корень берётся из нового `config.YANDEX_BACKUP_ROOT` (**по умолчанию `app:`**, `disk:` — для токена с полным доступом), путь ответа API больше не используется для DELETE (ротация удаляет по собственному `app:`-префиксу); `_yandex_error_text()` извлекает `error/description/message` из JSON-тела 403 и пишет в лог WARNING через `mask_secrets` (токен не утекает), причина попадает в `RuntimeError` → в статус бэкапа и `alerts`. Живая проверка на VPS: mkfolder 201, upload-href 200, PUT 201, list OK, DELETE 204 (тестовый файл удалён). Регресс: `tests/test_tg_recent.py::YandexDiskAppFolderTestCase` — 6/6 OK.
  - [ ] Шаг 3/3 🟢 Деплой на VPS (пересборка образа `tg-control-bot`) и контроль ночного бэкапа 03:00 МСК: в логах не должно быть `403 ForbiddenError`, в `app:/tg_control_backups` появляется новый `tg_backup_*.zip`.


### Этапы 9–11: Визионерские концепции (R&D)

- **Этап 9:** Голосовой ИИ-оператор («Телефон ↔ Облако 24/7 ↔ Локальный ПК»: цепочки действий голосом без кнопок с отчётом TTS).
  - **Теги:** `#voice-operator` `#pc-bridge` `#agent-chains` `#hands-free` `#orchestration`
  - **Скелет в коде:** `handlers/ai_handler.py`, `pc.py`, `pipeline.py`, `services/user_routines.py`, `services/tts.py`
  - **Суть:** Полноценный мультимодальный голосовой конвейер для управления сервером и ПК без нажатия кнопок.

- **Этап 10:** Делегирование и общие крипто-пространства `ENCv1` (связка «Основатель + Ассистент» / «Семья»: голосовые поручения с шифрованной передачей и контролем выполнения).
  - **Теги:** `#delegation` `#shared-vault` `#teamwork` `#assistant` `#collaboration`
  - **Скелет в коде:** `services/vault.py`, `handlers/projects_handler.py`, `services/user_routines.py`
  - **Суть:** Расширение модели шифрования `ENCv1` на доверенные группы для совместной работы над проектами.

- **Этап 11:** Личный цифровой телохранитель («Перешли сюда всё, в чём сомневаешься»: единый 1-клик конвейер проверки пересланных сообщений, ссылок, кружков и договоров PDF на фишинг, социнженерию, дипфейки и юридические риски).
  - **Теги:** `#bodyguard` `#anti-scam` `#contract-audit` `#phishing` `#safety-shield`
  - **Скелет в коде:** `services/security_scanner.py`, `handlers/security_handler.py`, `pipeline.py`, `services/gemini_ai.py`
  - **Суть:** Комплексная система верификации любого входящего контента в один клик с защитой от мошенников и дипфейков.
