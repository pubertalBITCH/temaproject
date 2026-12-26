# PROJECT_CONTEXT.md — ВЕКТОР (горячий кэш)

[ДИРЕКТИВА СЭР ВИЖН v2.0 -> АВТОНОМНЫЙ КОНВЕЙЕР]:
- [СТРАТЕГИЯ ОРКЕСТРА]: Фича сохраняет 100% продуктовой ценности без обрезков. Оркестр распределяет задачи по каналам (ORBITA 5.5 / OpenCode / Cline / Monster :8045) и запускает 3–5 параллельных потоков строго по непересекающимся файлам (File-Lock).
[ДИРЕКТИВА СВЕТОФОРА 80/20]: 80% 🟢 зелёные (<=3 файлов, параллельно, быстрые модели `monster/auto`, автопочинка до 2 попыток) и 20% 🔴 красные (ядро, БД, VPS, `[HEAVY]`, последовательно, полный `pytest`). Шапка: `Файлов: X/3 (список) | Канал: OpenCode/Cline/ORBITA | Lock: [файлы] | 💡 Запуск: в чистой вкладке (+)`.
[РЕВИЗИЯ ИДЕЙ]: Перед правкой кода сверяйся с `handoff/SYMBOLS.md`, `BACKLOG.md` (по 4-5 тегам-синонимам) и `handoff/REPO_MAP.md`. Развивай от скелета, читай диапазонами строк.
- [ПРАВИЛО 3-Х УДАРОВ]: 1-2 попытки фикс-теста делает 🟢 агент; на 3-й неудаче откат `git checkout -- <files>` и эскалация в 🔴 `[HEAVY]`.
- [ГИГИЕНА И ЭСТАФЕТА]: Запрет коммита `.env` и `data/`. Каждый коммит обновляет `SYMBOLS.md`, `REPO_MAP.md` и пишет семантический diff в `SESSION_ROLLING.md`.
- [СИГНАЛ ЗАВЕРШЕНИЯ ОРБИТЫ]: После вывода от ORBITA 5.5 начинать ответ строго с маркера `ГОТОВОГОТОВО` и краткой сводки.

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

