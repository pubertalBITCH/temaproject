# MASTER_TODO.md — Единый сквозной конвейер дел KOSMODROM (СЭР ВИЖН v2.0)

> Правило конвейера: идём сверху вниз по порядку, доводим каждый пункт на 100% (код + тесты + интеграция + коммит) и сразу переходим к следующему.

## Очередь исполнения (по рейтингу эффективности)

- [x] **[TASK-00] Базовый каркас «СЭР ВИЖН v2.0»** — `handoff/DIRECTIVE.md`, `core/sync_symbols.py`, `core/session_log.py`, `core/orchestrator.py`, `core/nightly_sweeper.py` (`#core #sir-vision #done`)
- [x] **[TASK-01] 🟢 Починить приватный страж репозитория (`test_hot_cache_guard.py`)** — убрать упоминания приватных маркеров из отслеживаемых файлов (`03_INQUISITOR/INCIDENTS_REPORT.md`, `archive/root_cleanup/*` и др.) и убедиться, что все тесты `tests/test_hot_cache_guard.py` зелёные (`#core #tests #privacy #green`)
- [x] **[TASK-02] 🟢 Latency-роутинг в `02_MONSTER_LAB/local_bridge.py`** — подключить реальную метрику `latency_ms` из `ai_router_stats.db` в `_compute_model_score` (штраф за медленные ответы > 5000 мс и бонус за быстрые < 1500 мс) + юнит-тест (`#monster_lab #router #latency #green`)
- [x] **[TASK-03] 🟢 GitHub R&D-радар и поисковик скиллов (`core/github_radar.py`)** — CLI/модуль поиска готовых open-source решений и MCP-инструментов по запросу через GitHub API с фильтрацией по звёздам/свежести + 4–5 тегов и юнит-тест (`#core #github #radar #skills #green`)
- [x] **[TASK-04] 🟢 Автопилот-конвейер «Змейка» (`core/autopilot.py`)** — цикл чтения незакрытых задач из `MASTER_TODO.md`, блокировка файлов (`orchestrator.py`), запуск `unittest` с авто-откатом при провале и отчёт в `SESSION_ROLLING.md` (`#core #autopilot #snake #automation #green`)
- [x] **[TASK-05] 🔴 Пульт управления на дашборде Инквизитора (`03_INQUISITOR/inquisitor_daemon.py` + `dashboard.html`)** — добавить POST-эндпоинты `/api/action/conclave`, `/api/action/nightly`, `/api/action/sync-symbols` и интерактивные кнопки запуска на дашборде `:8090` (`#inquisitor #dashboard #ui #heavy`)
- [x] **[TASK-06] 🔴 Финальный прогон всех тестов ядра и синхронизация релиза** — прогон `unittest` + `sync_symbols.py` + `sync_directives.py` + коммит и отчёт (`#core #release #verify #heavy`)

## Следующий виток (авто-продление конвейера)
- [x] **[TASK-07] 🟢 Починить `test_03_monster_local_placeholder_key_replaced_with_real_sk` и импорт `test_monster_e2e`** — привести `tests/test_kosmodrom_monster_bridge_e2e.py` и `tests/test_monster_e2e.py` к актуальным путям без приватных маркеров (`#core #tests #monster_lab #green`)
- [x] **[TASK-08] 🟢 Починить `test_create_project_generates_required_files` в `tests/test_core_tooling.py`** — синхронизировать шаблон генератора новых проектов с обновлёнными директивами СЭР ВИЖН v2.0 (`#core #tests #tooling #green`)
- [x] **[TASK-09] 🔴 Telegram-алерты и живой контроль Инквизитора (`03_INQUISITOR/inquisitor_daemon.py` :8090)** — убедиться, что фоновый HTTP-сервер `:8090` стабильно поднимается в отдельном процессе и шлёт алерты при деградации узлов (`#inquisitor #alerts #telegram #heavy`)

## Виток 3 — Стратегическая автоматизация и телеметрия (авто-продление)
- [x] **[TASK-10] 🟢 Единый CLI-пульт KOSMODROM (`core/cockpit.py`)** — сводный статус всех служб (`:8045` Monster, `:8090` Inquisitor, Планировщик задач, прогресс `MASTER_TODO.md`, статистика `ai_router_stats.db` по моделям/задержкам/стоимости) в одном выводе + юнит-тест (`#core #cockpit #telemetry #cli #green`)
- [x] **[TASK-11] 🟢 Авто-синхронизатор `MASTER_TODO.md` с `BACKLOG.md` (`core/autopilot.py`)** — функция авто-подпитки очереди из `BACKLOG.md`, когда все текущие задачи закрыты, чтобы конвейер никогда не простаивал + юнит-тест (`#core #autopilot #backlog #feed #green`)
- [x] **[TASK-12] 🔴 Полный прогон всех тестов ядра (`89/89`), синхронизация карт и пуш в удалённый репозиторий** — проверка 100% зелёного прогона + `git push` (`#core #release #push #heavy`)

## Авто-подпитка из BACKLOG.md (СЭР ВИЖН v2.0)
- [x] **[TASK-13] 🟢 Вшить жесткий предохранитель [БЮДЖЕТ ПРОМПТА] (1 микро-задача, максимум 3 пункта, разделение кода и деплоя) в базовый шаблон директивы светофора для экономии квот моделей и защиты от обрывов сессий (#core #release-v1-1 #prompts #quota #workflow)**
- [x] **[TASK-14] 🟢 Нулевая фаза «GitHub R&D-радар и поисковик скиллов» (`core/github_radar.py`): автоматический поиск готовых open-source библиотек, MCP-серверов и AI-скиллов на GitHub перед стартом разработки с фильтрацией по активности/лицензии и выдачей 3 лучших готовых решений, чтобы не изобретать велосипед (`#core #github #radar #skills #research`).**
- [x] **[TASK-15] 🔴 Шаг 9/12 Локальное векторное хранилище с шифрованием `ENCv1` и гибридный поиск в контексте ИИ (`services/rag_index.py`, `services/vault.py`, `handlers/notes_handler.py`, `services/gemini_ai.py`, `tests/...`)**
- [x] **[TASK-16] 🟢 Шаг 5/12 🟢 Кнопки запуска шаблонов и распознавание триггеров при обработке голоса/текста (`ui/keyboards.py`, `handlers/ai_handler.py`, `texts.py`)**

## Виток 4 — Интеллектуальный автопилот и самообучение (авто-продление)
- [x] **[TASK-17] 🟢 Команда `python core/autopilot.py --run` (живой диспетчер очереди)** — добавить CLI-флаги `--run`, `--refill`, `--status` в `core/autopilot.py`, чтобы одной командой прогонять проверки пачки задач и обновлять `MASTER_TODO.md` + юнит-тест (`#core #autopilot #cli #runner #green`)
- [x] **[TASK-18] 🟢 Авто-анализатор неэффективных моделей в `core/cockpit.py`** — добавить в пульт подсветку моделей с низким success-rate (`< 40%` при `>= 5` запросах) с рекомендацией понизить их приоритет в `opencode.json` + юнит-тест (`#core #cockpit #analytics #router #green`)
- [x] **[TASK-19] 🔴 Финальная синхронизация витка 4: прогон всех тестов ядра (`90+`), обновление карт и `git push`** — верификация 100% зелёных тестов и отправка в репозиторий (`#core #release #push #heavy`)

## Виток 5 — Блок А: Предельное усиление Ядра KOSMODROM
- [x] **[TASK-20] 🟢 Авто-карантин хронически падающих моделей в `02_MONSTER_LAB/local_bridge.py`** — штраф `-55` при `total >= 10` и `success_rate < 25%` + юнит-тест (`#monster_lab #router #quarantine #green`)
- [x] **[TASK-21] 🟢 Параллельный раннер воркеров в `core/orchestrator.py`** — `run_parallel_batch` на `ThreadPoolExecutor` с прогоном команд и авто-очисткой worktree + юнит-тест (`#core #orchestrator #parallel #worktree #green`)
- [x] **[TASK-22] 🟢 Авто-тюнинг `opencode.json` (`core/cockpit.py --tune-router`)** — пересортировка моделей по живому КПД из `ai_router_stats.db` с бэкапом + юнит-тест (`#core #cockpit #opencode #auto-tune #green`)
- [x] **[TASK-23] 🟢 GitHub Actions CI-страж (`.github/workflows/ci.yml`)** — авто-запуск `unittest` тестов ядра и стража приватности при пуше (`#core #ci #github-actions #guard #green`)
- [x] **[TASK-24] 🟢 Дедупликация алертов Инквизитора (`03_INQUISITOR/inquisitor_daemon.py`)** — защита от спама одинаковыми алертами в рамках окна времени (`#inquisitor #alerts #dedup #green`)
- [x] **[TASK-25] 🟢 Веб-виджет Светофора на дашборде Монстра (`02_MONSTER_LAB/dashboard.py`)** — отображение статистики запросов по каналам и задержек (`#monster_lab #dashboard #ui #green`)
- [x] **[TASK-26] 🔴 Верификация Блока А (все тесты ядра зелёные + синхронизация карт)** (`#core #verify #heavy`)

## Виток 6 — Блок Б: Продуктовые и монетизационные модули
- [x] **[TASK-27] 🟢 Аудит и доработка счётчика сэкономленного времени (`services/funnel_stats.py`)** (`#product #funnel #stats #green`)
- [x] **[TASK-28] 🟢 Аудит и усиление контроля квот/даунгрейда (`services/billing.py` + `services/gemini_ai.py`)** (`#product #billing #quota #green`)
- [x] **[TASK-29] 🟢 Аудит и усиление реферальной программы (`services/billing.py` + `handlers/billing_handler.py`)** (`#product #referral #growth #green`)
- [x] **[TASK-30] 🟢 Аудит оплаты Telegram Stars (`handlers/billing_handler.py`)** (`#product #stars #payments #green`)
- [x] **[TASK-31] 🟢 Аудит автоочистки сервисного шума (`src/ui/cleaner.py`)** (`#product #ui #cleaner #green`)
- [x] **[TASK-32] 🟢 Аудит утреннего/вечернего брифинга (`services/briefing.py`)** (`#product #briefing #schedule #green`)
- [x] **[TASK-33] 🟢 Аудит «Второго мозга» Vault Q&A (`services/rag_index.py` + `handlers/notes_handler.py`)** (`#product #vault #rag #green`)
- [x] **[TASK-34] 🟢 Аудит веб-админки (`src/admin_dashboard.py`)** (`#product #admin #dashboard #green`)
- [x] **[TASK-35] 🔴 Полный прогон всех тестов ядра и подпроекта (`unittest` + `pytest`)** (`#all #tests #verify #heavy`)
- [x] **[TASK-36] 🔴 Финальная синхронизация карт, живой статус `:8045`/`:8090` и `git push`** (`#release #push #heavy`)

## Авто-подпитка из BACKLOG.md (СЭР ВИЖН v2.0)
- [x] **[TASK-37] 🟢 Шаг 6/12 🟢 Волна 1 (часть 1): локальный парсер метаданных EXIF / C2PA / следов редакторов (`services/security_scanner.py`, `services/media_tools.py`, `tests/test_security_scanner.py`)**
- [x] **[TASK-38] 🟢 Шаг 7/12 🟢 Волна 1 (часть 2): Vision-оценка артефактов для фото и документов в разделе «Проверка» (`handlers/security_handler.py`, `services/gemini_ai.py`, `texts.py`)**
- [x] **[TASK-39] 🟢 Шаг 10/12 🔴 Волна 2 (Pro): нарезка 5 кадров видео через `ffmpeg` + пакетная Vision-проверка и гейтинг по подписке Pro (`services/media_tools.py`, `services/security_scanner.py`, `handlers/security_handler.py`, `services/billing.py`, `tests/...`)**

## Авто-подпитка из BACKLOG.md (СЭР ВИЖН v2.0)
- [x] **[TASK-40] 🟢 Шаг 8/12 🟢 Шифрованное хранение OAuth-токенов (`ENCv1`) и клиент API календарей (`services/calendar_sync.py`, `services/vault.py`, `tests/test_calendar_sync.py`)**
- [x] **[TASK-41] 🟢 Шаг 11/12 🔴 Поднятие OAuth-коллбэка с доменом/SSL и привязка аккаунтов в меню (`notify_server.py`, `config.py`, `handlers/start_handler.py`, `ui/keyboards.py`, `tests/...`)**
- [x] **[TASK-42] 🟢 Шаг 12/12 🔴 Tool Calling ИИ для управления встречами + инъекция расписания в утренний брифинг (`services/gemini_ai.py`, `services/calendar_sync.py`, `services/briefing.py`, `handlers/ai_handler.py`, `tests/...`)**
- [x] **[TASK-43] 🟢 Шаг 4/4 🟢 Контроль ночного бэкапа 03:00 МСК 14.12.2026: бэкап 13.12 в 00:00 UTC отработал ещё на старом образе — WARNING `Яндекс.Диск API PUT: HTTP 403` + `GET: HTTP 403`; папка `app:/private_project_backups` на Диске создана (read-only проба), но пуста — после деплоя ожидается новый `tg_backup_*.zip` без 403.**

## Виток 9 — Усиление сильных сторон: самоочистка БД, Release Doctor и сквозной аудит
- [x] **[TASK-44] 🟢 Очистка статистики роутера от служебного алиаса `auto` (`02_MONSTER_LAB/local_bridge.py` + `ai_router_stats.db`)** — удалить накопленные фантомные записи `model='auto'` (0/274) из `model_stats` и гарантировать их фильтрацию при записи + юнит-тест (`#monster_lab #db #cleanup #green`)
- [x] **[TASK-45] 🟢 Единый диагност релиза (`core/release_doctor.py`)** — автоматическая проверка здоровья всех 3 портов (`8765`, `8045`, `8090`), целостности SQLite БД (`PRAGMA integrity_check`), лимита горячего кэша и чистоты `git status` + юнит-тест (`#core #doctor #health #integrity #green`)
- [x] **[TASK-46] 🟢 Интеграция `release_doctor` в `core/cockpit.py` и `core/nightly_sweeper.py`** — вывод индекса здоровья империи прямо в CLI-пульт и в ночной автопатруль (`#core #cockpit #nightly #integration #green`)
- [x] **[TASK-47] 🔴 Финальный прогон всех тестов ядра и продукта, синхронизация карт и пуш Витка 9** (`#core #release #push #heavy`)

## Авто-подпитка из BACKLOG.md (СЭР ВИЖН v2.0)
- [x] **[TASK-48] 🟢 Скриншоты/фото в «Предложить идею автору» с пересылкой владельцу (`#feedback` `#screenshots` `#media` `#support` `#ux`)**
- [x] **[TASK-49] 🟢 Опциональное подключение голосовых OpenAI (Whisper + OpenAI TTS) (`#voice` `#openai` `#whisper` `#tts` `#audio`)**
- [x] **[TASK-50] 🟢 Триггер `qwen/qwen4-max` в OpenRouter-каскаде строго для Pro при выручке 5 000–15 000 ₽ (`#openrouter` `#qwen` `#pro` `#models` `#billing`)**
- [x] **[TASK-51] 🟢 Сводный реестр всех фич → мультфильм в закреп + финальная «внешка» (`#onboarding` `#video` `#features` `#branding` `#pinned`)**
- [x] **[TASK-52] 🟢 Побочный продукт А: Chrome Extension «Датчик топлива / индикатор лимитов ИИ» для ChatGPT, Claude, Gemini, DeepSeek (`#extension` `#chrome` `#limits` `#saas` `#sideproject`)**
- [x] **[TASK-53] 🟢 Шаг 1/3 🔴 Периметр VPS — UFW (закрытие портов кроме SSH), Fail2Ban, sysctl SYN-cookies (`#security` `#vps` `#ufw` `#fail2ban` `#hardening`)**
