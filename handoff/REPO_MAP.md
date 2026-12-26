# REPO_MAP.md — компактная карта ВЕКТОРА

Автообновление: `python core/auto_backup.py --repo-map` или при каждом бэкапе.
Формат: `путь` — первая строка docstring; открывай модуль шапкой `limit=30`.

## core/
- `core/__init__.py` — Пакет core — системные скрипты temaproject.
- `core/auto_backup.py` — Умный бэкап ВЕКТОРА: SHA-256, ротация, Git Auto-Sync и карта репозитория.
- `core/autopilot.py` — Автопилот-конвейер «Змейка» KOSMODROM (СЭР ВИЖН v2.0).
- `core/cockpit.py` — Единый CLI-пульт управления империей KOSMODROM (СЭР ВИЖН v2.0).
- `core/config.py` — Загрузка конфигурации и секретов из .env.
- `core/deploy.py` — Универсальный безопасный скрипт деплоя core/deploy.py.
- `core/github_radar.py` — GitHub R&D-радар и поисковик скиллов KOSMODROM (СЭР ВИЖН v2.0).
- `core/healthcheck.py` — Лёгкая самодиагностика экосистемы ВЕКТОРА: env, ffmpeg, диск, Git, порт, ядро.
- `core/new_project.py` — Генератор новых проектов ВЕКТОРА: код, тесты и ленивый скилл.
- `core/nightly_sweeper.py` — Ночной автономный патруль KOSMODROM (Nightly Sweeper).
- `core/orchestrator.py` — Автономный диспетчер параллельных потоков KOSMODROM (СЭР ВИЖН v2.0).
- `core/push.py` — Кроссплатформенный пуш ВЕКТОРА: тесты → бейджи → карта → индекс → commit → push.
- `core/release_doctor.py` — Единый диагност здоровья и целостности империи KOSMODROM (СЭР ВИЖН v2.0).
- `core/repo_index.py` — Сверхбыстрый AST-индексатор символов ВЕКТОРА: одна строка на модуль.
- `core/run_tests.py` — Единый быстрый раннер всех тестов ВЕКТОРА.
- `core/session_log.py` — Кольцевой журнал сессий для эстафеты чатов (FIFO, 10 шагов).
- `core/setup.py` — Первичная настройка ВЕКТОРА: .env из .env.example и режим обновлений.
- `core/sync_directives.py` — без docstring
- `core/sync_symbols.py` — без docstring
- `core/telemetry.py` — Анонимный учёт установок и обновлений ВЕКТОРА.
- `core/tests/test_deploy.py` — Тесты для core/deploy.py и охранник безопасности репозитория.
- `core/tests/test_hot_cache_compact.py` — Тест лимита 22-26 строк в PROJECT_CONTEXT.md (горячий кэш) с защитой <= 32 непустых строк.
- `core/tests/test_traffic_light.py` — Тесты для проверки механического турникета 80/20 в push.py, директивы в SESSION_ROLLING.md и PROJECT_CONTEXT.m
- `core/update.py` — Безопасное обновление ядра ВЕКТОРА с изоляцией пользовательских данных.
