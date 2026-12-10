# PROJECT_CONTEXT.md — КОСМОДРОМ (горячий кэш)

[ДИРЕКТИВА СВЕТОФОРА 80/20]: Поток задач режь в очередь раздельных промптов (Шаг 1/N: сначала 🟢 ≤3 файлов/--green, затем 🔴 --red), сохраняя очередь в BACKLOG.md. В КАЖДЫЙ выдаваемый промпт вставляй строку: «Файлов: X/3 | 💡 Запуск: в чистой вкладке (+)».
[РЕВИЗИЯ ИДЕЙ]: Перед новой идеей проверь реестр фич, BACKLOG.md (с синонимами) и SYMBOLS.md — если скелет есть, продолжай от него. Новые записи в BACKLOG.md сохраняй с 4–5 тегами-синонимами.

> Детали — `handoff/REPO_MAP.md` и `handoff/SYMBOLS.md`. История — `handoff/CHANGELOG_ARCHIVE.md` **только по запросу**.

## 1. Репозитории
- Корень: `<PROJECT_ROOT>`; репо `main` private, только чистое ядро (`projects/*` игнор).
- 3 репо: `temaproject` (core) и приватные проекты в `projects/*` (каждый со своим origin).
- `core/push.py` — тесты, бейджи, `REPO_MAP.md`, `SYMBOLS.md`, commit/push во все 3 репо (`Ctrl+Alt+G`).

## 2. Инфраструктура
- Продакшн VPS Москва: `<VPS_IP>` (`/opt/<project>/`, Docker, 152-ФЗ + ENCv1); прокси Финляндия: `<PROXY_IP>:10808`.
- Локальный паспорт (IP, SSH, ключи, SNI): `INFRA_PASSPORT.md` (в `.gitignore`).
- Каскад ИИ: Gemini → Groq → OpenRouter (BYOK + серверный пул).
- Python: `python` / `pythonw.exe` (subprocess с `CREATE_NO_WINDOW`).

## 3. Живые службы
- `AutoBackup` (Task Scheduler): `pythonw.exe core/auto_backup.py` каждые 30 мин (SHA-256 дифф, ротация 20 копий, `Ctrl+Alt+B`).
- `ProjectWatchdog` (Task Scheduler): `pythonw.exe projects/<name>/src/watchdog.py`; notify-порт `127.0.0.1:8765`.
- AHK-панель: `AutoHotkey64.exe core/screenshot.ahk`; `F8` / `Ctrl+]` / `Ctrl+Alt+B/G/P/L/H/C` (выбор кэша) / `Ctrl+Alt+J` (живой журнал).

## 4. Запуск и проверка
- Тесты (обязательно перед пушем): `python core/run_tests.py` — **452 зелёных (ядро + профили проектов + интеграционные)**.
- Пуш всех репо: `python core/push.py "сообщение"` (использует `.git/index.lock` для защиты от гонки с `AutoBackup`).

## 5. Эстафета сессий
- Кольцевой журнал: `handoff/SESSION_ROLLING.md` (FIFO 10, свежие сверху, ~6-8 КБ). Менеджер: `core/session_log.py` (`add` / `log-push` / `sanitize`).
- Автозапись: `core/push.py` пишет шаг после успешного пуша; агент обязан добавлять компактную запись после каждого выполненного запроса.
- Хоткей `Ctrl+Alt+J` копирует санитайзенный журнал (секреты маскируются). Перед внешним чатом: сначала `Ctrl+Alt+C` (кэш), потом `Ctrl+Alt+J` (журнал).
