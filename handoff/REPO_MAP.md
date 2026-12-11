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
