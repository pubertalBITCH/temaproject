# REPO_MAP.md — компактная карта КОСМОДРОМА

Автообновление: `python core/auto_backup.py --repo-map` или при каждом бэкапе.
Формат: `путь` — первая строка docstring; открывай модуль шапкой `limit=30`.

## core/
- `core/__init__.py` — Пакет core — системные скрипты temaproject.
- `core/auto_backup.py` — Умный бэкап КОСМОДРОМА: SHA-256, ротация, Git Auto-Sync и карта репозитория.
- `core/config.py` — Загрузка конфигурации и секретов из .env.
- `core/deploy.py` — Универсальный безопасный скрипт деплоя core/deploy.py.
- `core/healthcheck.py` — Лёгкая самодиагностика экосистемы КОСМОДРОМА: env, ffmpeg, диск, Git, порт, ядро.
- `core/new_project.py` — Генератор новых проектов КОСМОДРОМА: код, тесты и ленивый скилл.
- `core/push.py` — Кроссплатформенный пуш КОСМОДРОМА: тесты → бейджи → карта → индекс → commit → push.
- `core/repo_index.py` — Сверхбыстрый AST-индексатор символов КОСМОДРОМА: одна строка на модуль.
- `core/run_tests.py` — Единый быстрый раннер всех тестов КОСМОДРОМА.
- `core/session_log.py` — Кольцевой журнал сессий для эстафеты чатов (FIFO, 10 шагов).
- `core/setup.py` — Первичная настройка КОСМОДРОМА: .env из .env.example и режим обновлений.
- `core/telemetry.py` — Анонимный учёт установок и обновлений КОСМОДРОМА.
- `core/tests/test_deploy.py` — Тесты для core/deploy.py и охранник безопасности репозитория.
- `core/tests/test_hot_cache_compact.py` — Тест лимита 22-26 строк в PROJECT_CONTEXT.md (горячий кэш) с защитой <= 32 непустых строк.
- `core/tests/test_traffic_light.py` — Тесты для проверки механического турникета 80/20 в push.py, директивы в SESSION_ROLLING.md и PROJECT_CONTEXT.m
- `core/update.py` — Безопасное обновление ядра КОСМОДРОМА с изоляцией пользовательских данных.
## projects/
- `projects/downloads_cleaner/cleaner.py` — Умный сортировщик папки «Загрузки».
- `projects/downloads_cleaner/src/main.py` — Точка входа проекта downloads_cleaner.
- `projects/downloads_cleaner/src/utils.py` — Утилиты проекта.
- `projects/downloads_cleaner/tests/test_cleaner.py` — Автотесты для cleaner.py — умного сортировщика папки «Загрузки».
- `projects/downloads_cleaner/tests/test_main.py` — Тесты проекта.
- `projects/tg_control/core/__init__.py` — Локальное ядро продукта tg_control (конфигурация и анонимная телеметрия).
- `projects/tg_control/core/config.py` — Конфигурация tg_control: локальный .env с fallback на корень КОСМОДРОМА.
- `projects/tg_control/core/telemetry.py` — Анонимный учёт установок tg_control (локальная копия ядерного модуля).
- `projects/tg_control/notify_done.py` — Скрипт уведомления о завершении деплоя
- `projects/tg_control/src/bot.py` — без docstring
- `projects/tg_control/src/config.py` — Конфигурация TG-панели: токены, пути, TTL и владелец из .env.
- `projects/tg_control/src/handlers/__init__.py` — Обработчики TG-панели: заметки, ссылки, конвейер и ПК.
- `projects/tg_control/src/handlers/ai_handler.py` — не разобрано
- `projects/tg_control/src/handlers/billing_handler.py` — Оплата Telegram Stars (XTR), Hard Trial и рефералы TG-панели.
- `projects/tg_control/src/handlers/media_handler.py` — Обработчик ссылок: конспект, MP3, нативное видео и выжимки статей.
- `projects/tg_control/src/handlers/notes_handler.py` — Заметки, идеи и умные напоминания: per-user CRUD, поиск, inline-правка, голос.
- `projects/tg_control/src/handlers/pc_handler.py` — не разобрано
- `projects/tg_control/src/handlers/pipeline_handler.py` — Конвейер файлов: приём документа, фото или видео и кнопки форматов.
- `projects/tg_control/src/handlers/projects_handler.py` — Голосовой конструктор проектов: Zero-Trust TZ, версии, откаты и ZIP.
- `projects/tg_control/src/handlers/security_handler.py` — Антифишинг и сканер безопасности: режим «🛡️ Проверка» и вердикты.
- `projects/tg_control/src/handlers/start_handler.py` — Первый вход: Hard Trial, deep links ref_/src_, награда после 3 действий.
- `projects/tg_control/src/housekeeping.py` — Долгая эксплуатация: уборка осиротевших временных файлов и битого JSON.
- `projects/tg_control/src/main.py` — Точка входа TG-панели: пульт ВЕКТОР.
- `projects/tg_control/src/media_dl.py` — Загрузка медиа и статей по URL с максимальным качеством и метаданными.
- `projects/tg_control/src/notes.py` — Заметки, идеи и напоминания: per-user JSON+MD+voice в notes/users/<user_id>/.
- `projects/tg_control/src/notify_server.py` — HTTP push-сервер 127.0.0.1:<port>/notify для доставки в Telegram.
- `projects/tg_control/src/pc.py` — Сервер ВЕКТОРА: статус, хвост лога и мягкий рестарт.
- `projects/tg_control/src/pipeline.py` — Конвертации файлов: изображения, документы, таблицы, аудио и ZIP.
- `projects/tg_control/src/safe_text.py` — Безопасный текст для Telegram: лимит 4096, разбиение и экранирование HTML.
- `projects/tg_control/src/send_push.py` — Отправить пуш админу: python src/send_push.py "текст".
- `projects/tg_control/src/services/__init__.py` — Фоновые сервисы TG-панели (GitHub-радар напарника и т.п.).
- `projects/tg_control/src/services/alerts.py` — Сторожевой модуль «Чёрный ящик»: алерты владельцу о сбоях и ресурсах.
- `projects/tg_control/src/services/billing.py` — Коммерческая воронка TG-панели: Hard Trial, единый Pro, Stars и рефералы.
- `projects/tg_control/src/services/briefing.py` — Утренний брифинг в 09:00 по личному часовому поясу пользователя.
- `projects/tg_control/src/services/calendar_ics.py` — Экспорт напоминания в стандартный iCalendar (.ics) для Google/Apple.
- `projects/tg_control/src/services/cloud_backup.py` — Бэкап данных: ZIP данных пользователей → Яндекс.Диск / Telegram-канал.
- `projects/tg_control/src/services/daily_analytics.py` — Аналитика дня по заметкам и обновлениям проектов пользователя.
- `projects/tg_control/src/services/disk_guard.py` — Защита свободного места: порог 500 МБ, принудительная уборка и отказ загрузок.
- `projects/tg_control/src/services/error_tracker.py` — Единый нумерованный трекер ошибок и сводки в 10:00 и 22:00.
- `projects/tg_control/src/services/gemini_ai.py` — не разобрано
- `projects/tg_control/src/services/github_radar.py` — Радар репозиториев: git и GitHub API.
- `projects/tg_control/src/services/media_tools.py` — Изменение скорости аудио/видео 0.25×–20× и подготовка видео для Telegram.
- `projects/tg_control/src/services/network.py` — Сетевой backoff polling Telegram: 2 -> 5 -> 15 -> 30 сек без спама ошибками.
- `projects/tg_control/src/services/progress.py` — Живой потоковый прогресс-бар в Telegram без спама API (≤1 правки в 2 сек).
- `projects/tg_control/src/services/security_scanner.py` — Антифишинг и сканер безопасности ссылок/файлов (🛡️ Проверка).
… ещё 41 строк; лимит 70.
