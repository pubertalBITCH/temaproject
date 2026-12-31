# PROJECT_CONTEXT.md — ВЕКТОР (горячий кэш)

<!-- DIRECTIVE:START -->
# ДИРЕКТИВА AI-FACTORY v5.1 — ТУРБО-ОРКЕСТР И КОНСИЛЬЕР

- [ВЕРХОВНЫЙ ВИЗИОНЕР (СЭР ВИЖН) / ОРКЕСТР / КОНСИЛЬЕР-ИНКВИЗИТОР]: Вертикаль власти. Пользователь задает стратегический вектор и цели. Система воплощает замысел на 100% без обрезков.
- [ОРКЕСТР И РАСПРЕДЕЛЕНИЕ РОЛЕЙ]: Распределение 4-6 OpenCode + 1 Cline + 1 ORBITA с изоляцией по `git worktree`.
- [СИГНАЛ ЗАНЯТОСТИ LOCKS.JSON]: Синхронизация и блокировки через `LOCKS.json`.
- [СВЕТОФОР 80/20]: 🟢 Менее 3 файлов, параллельно, быстрые модели + 🔴 Ядро/VPS, последовательно, `[HEAVY]`.
- [РЕВИЗИЯ ИДЕЙ]: Ревизия идей по BACKLOG / SYMBOLS / подкартам.
- [ПРАВИЛО 3-Х УДАРОВ]: Ограничение на количество попыток исправления ошибки перед эскалацией.
- [ГИГИЕНА И БЕЗОПАСНОСТЬ]: Строгий запрет на коммит `.env` и `data/`, автообновление `STATE.json` и сигнал `ГОТОВОГОТОВО`.
<!-- DIRECTIVE:END -->

> Детали — `handoff/REPO_MAP.md` и `handoff/SYMBOLS.md`. История — `handoff/CHANGELOG_ARCHIVE.md` **только по запросу**.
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

