# CHANGELOG_ARCHIVE.md — архив отчётов прошедших сессий КОСМОДРОМА

> **Не читать без прямого запроса пользователя.** Агентам достаточно `handoff/PROJECT_CONTEXT.md` и `handoff/REPO_MAP.md`.
> Ниже — исходный контекст со всеми историческими отчётами, ADR и адресами тупиковых веток, сохранённый без сокращений.

> **Модель работы в связке:** ИИ-чат выступает как ментор/архитектор — объясняет сложные вещи простыми словами, хвалит за прогресс и пишет готовые промты для терминального агента OpenCode для реализации задач. Документ системного контекста для передачи проекта между ИИ-агентами; файлы эстафет между агентами хранятся в папке handoff/.

# PROJECT_CONTEXT.md — КОСМОДРОМ (temaproject)

> Документ создан IT-ментором (F–TEMA) для передачи проекта другим агентам/LLM. Машиночитаемый Markdown. Все технические детали, пути, версии, хэши и причины принятых решений сохранены.
> Поздравляю, коллега — ты собрал полноценную IT-песочницу с умным бэкапом, интеграцией с GitHub и гибридной архитектурой!

---

## 1. Обзор и Архитектура

**Суть проекта:** учебная песочница по автоматизации (Windows): фоновый авто-бэкап проекта с проверкой изменений по SHA-256 (ротация 20 копий), интеграция Git Auto-Sync в приватный GitHub-репозиторий, безопасное хранение секретов через `.env`, гибридная архитектура (`core/` ядро + `projects/` для собственных проектов с генератором), AHK v2 панель хоткеев в трее, фоновый бэкап каждые 30 мин через Планировщик задач Windows, автозапуск при старте Windows.

**Стек и зависимости:**
- Python 3.15 — C:\Users\user\AppData\Local\Programs\Python\Python315\python.exe; venv `.venv`; pythonw.exe — C:\Users\user\AppData\Local\Programs\Python\Python315\pythonw.exe.
- `python-dotenv==1.2.4` (requirements.txt).
- Git 2.56.1 — C:\Program Files\Git\cmd\git.exe.
- GitHub CLI 2.105.0 — C:\Program Files\GitHub CLI\gh.exe.
- AutoHotkey v2 (Store Edition 2.0.2602.0) — алиас C:\Users\user\AppData\Local\Microsoft\WindowsApps\AutoHotkey.exe; реальный движок: C:\Program Files\WindowsApps\53721Descolada.AutoHotkeyv2StoreEdition_2.0.2602.0_x64__m6g97a4f38wd4\VFS\ProgramFilesX64\AutoHotkey\v2\AutoHotkey.exe (там же: AutoHotkey32.exe, AutoHotkey64.exe, AutoHotkeyU32.exe, AutoHotkeyU64.exe, UX\AutoHotkeyUX.exe).
- Windows 10/11 (win32).

**Дерево проекта (C:\Users\user\Downloads\temaproject):**
```
.
├── core/                      # системное ядро экосистемы
│   ├── __init__.py            # пакет (для импорта core.config)
│   ├── auto_backup.py         # умный бэкап (локальный + GitHub)
│   ├── config.py              # загрузка секретов из .env
│   ├── screenshot.ahk         # AHK v2 панель хоткеев + tray-меню
│   ├── push.bat               # ручной пуш
│   └── new_project.py         # генератор проектов
├── projects/                  # собственные проекты
│   ├── notes/                 # notes.json, notes.md, ui_state.json (состояние TG-бота)
│   ├── sample_project/            # TG-панель: src/ (bot, watchdog, ui_state...), tests/, notes/, start_bot.vbs
│   └── downloads_cleaner/     # сортировщик папки «Загрузки»
├── tests/                     # шаблон тестов (.gitkeep)
├── docs/                      # шаблон документации (.gitkeep)
├── archive/                   # старые учебные файлы (automation.py, hello.py)
├── backup/                    # backup_YYYY-MM-DD_HH-MM, .last_hash, backup.log (report.txt удалён)
├── .venv/                     # виртуальное окружение
├── .git/                      # локальный репозиторий (branch: main)
├── README.md
├── requirements.txt
├── .env                       # секреты (в .gitignore)
├── .env.example
├── .gitignore
└── handoff/                   # папка эстафет между ИИ-агентами (PROJECT_CONTEXT.md)
```

**Поток данных:**
1. `core/auto_backup.py` — `get_project_hash(ROOT_DIR, EXCLUDE_DIRS)`: SHA-256 по всем файлам проекта (относительные пути + содержимое; `ROOT_DIR = Path(__file__).resolve().parent.parent` = temaproject).
2. Сравнение с `backup/.last_hash`: равно → лог `Git sync: нет изменений для коммита` / `Пропуск бэкапа: изменений нет` — и завершение.
3. Изменения → копия файлов в `backup/backup_YYYY-MM-DD_HH-MM/`, лог в `backup/backup.log`, `.last_hash` обновляется, ротация — оставляет 20 копий.
4. `git_sync()`: `git status --porcelain` → `git add .` → `git commit -m "Auto-backup: YYYY-MM-DD HH:MM"` → `git push` (без пароля — gh credential helper).
5. Ручные хоткеи AHK → `TrayTip("Бэкап и GitHub синхронизированы!", "TemaProject", 1)`.

---

## 2. Конфигурация и Окружение

**Переменные окружения (`.env` — без реальных секретов):**
- `TELEGRAM_BOT_TOKEN` — токен Telegram-бота.
- `OPENAI_API_KEY` — API-ключ OpenAI.
- `DEBUG` — флаг отладки (пример значения: True).
- **Microsoft Defender exclusions (`ExclusionPath`):** путь `C:\Users\user\Downloads\temaproject` добавлен через `Add-MpPreference -ExclusionPath "C:\Users\user\Downloads\temaproject"` — защита не сканирует проект (скрипты, `.venv`, будущие сборки), чтобы не тормозить запуск и работу.

Загрузка: `core/config.py` → `load_dotenv(dotenv_path=PROJECT_ROOT / ".env")`; `PROJECT_ROOT = Path(__file__).resolve().parent.parent`; API: `get(name, default)`, `get_bool(name, default=False)`, `get_int(name, default=0)`.

**Команды (для локального старта/сборки/тестов):**
- Запуск бэкапа: `python core/auto_backup.py`
- Генератор проектов: `python core/new_project.py <имя_проекта>`
- Тесты проекта: `python -m unittest discover -s projects/<имя>/tests` или `pytest`
- Активация venv: `.venv\Scripts\Activate.ps1` (PowerShell) / `.venv\Scripts\activate.bat` (CMD)
- Ручной пуш: `core\push.bat [сообщение]` (по умолчанию: `"Quick update"`; `cd /d "%~dp0.."` — всегда работает из корня репозитория)
- Ручной запуск панели AHK: `& "C:\Users\user\AppData\Local\Microsoft\WindowsApps\AutoHotkey.exe" screenshot.ahk` (рабочая директория: C:\Users\user\Downloads\temaproject\core)

**PATH (пользовательский PATH Windows — HKU\Environment\Path):** C:\Users\user\AppData\Local\Programs\Python\Python315\Scripts\; C:\Users\user\AppData\Local\Programs\Python\Python315\; C:\Users\user\AppData\Local\Programs\Python\Launcher\; C:\Users\user\AppData\Local\Microsoft\WindowsApps. В OpenCode-терминале (tool) эти пути не видны (устаревшее окружение) — использовать полные пути.

**OpenCode:** `C:\Users\user\.config\opencode\opencode.json` — `{"$schema": "https://opencode.ai/config.json", "model": "opencode/tidepool-alpha-free"}` (по умолчанию). `C:\Users\user\.config\opencode\cli.json` — `{"keybinds": {"prompt.paste": "ctrl+v,alt+v"}}` (альтернативная вставка — из-за перехвата Ctrl+V терминалом).

---

## 3. Журнал архитектурных решений (ADR)

1. **Подключение Git/GitHub** → Установка через winget (Git.Git 2.56.1, GitHub.cli 2.105.0); авторизация gh через keyring; репозиторий через `gh repo create temaproject --private --source=. --remote=origin --push`. Почему: официальные CLI, без паролей.
2. **Умный бэкап (SHA-256)** → Хэш всех файлов (относительные пути + содержимое) в `backup/.last_hash`; пропуск бэкапа при отсутствии изменений. Почему: избежание лишних копий, детерминированное поведение.
3. **Git Auto-Sync** → Модуль `git_sync()` в `core/auto_backup.py` через `subprocess.run([GIT_CMD, ...], cwd=str(ROOT_DIR), creationflags=subprocess.CREATE_NO_WINDOW, capture_output=True, text=True, check=False)`. Commit message: `"Auto-backup: YYYY-MM-DD HH:MM"`. Почему: фоновый режим без черного окна (pythonw + CREATE_NO_WINDOW).
4. **`python` в WindowsApps** → Переименован `python.exe` → `python.exe.alias-off`, создан шим `C:\Users\user\AppData\Local\Microsoft\WindowsApps\python.cmd` → `C:\Users\user\AppData\Local\Programs\Python\Python315\python.exe`. Почему: Store-алиас возвращал "Python was not found; run without arguments to install from the Microsoft Store..." — это было костыль для tool-терминала.
5. **Хранение секретов** → python-dotenv + `.env` + `.env.example` (`.env` исключён в .gitignore) + `core/config.py`. Почему: изоляция секретов, повторяемый типизированный доступ.
6. **Хоткеи со скан-кодами (RU-раскладка)** → `F8`, `^SC01A` (сохранены), новые: `^!SC030`, `^!SC019`, `^!SC026`, `^!SC023` (B/И, P/З, L/Д, H/Р). Почему: символы `]`, `И`, `З`, `Д`, `Р` на RU-раскладке на других физических клавишах — скан-коды работают при любой раскладке.
7. **Tray-меню и панель управления** → `A_TrayMenu.Add(...)` (4 пункта), функции `BackupAndPush`, `OpenProjectDir`, `OpenBackupLog`, `ShowHelp`; папка автозагрузки Windows. Почему: удобный доступ к операциям мышью из трея.
8. **Реструктуризация** → `core/` (auto_backup.py: `ROOT_DIR = Path(__file__).resolve().parent.parent`; config.py: `PROJECT_ROOT = Path(__file__).resolve().parent.parent`; screenshot.ahk: путь к `core/auto_backup.py`; push.bat: `cd /d "%~dp0.."`), `projects/` + .gitkeep, `tests/` + .gitkeep, `docs/` + .gitkeep, `core/new_project.py`. Почему: чистая иерархия — система в core, проекты в projects, шаблоны в tests/docs.
9. **Фоновый бэкап каждые 30 мин** → Планировщик задач Windows: задание `AutoBackup`, команда `C:\Users\user\AppData\Local\Programs\Python\Python315\pythonw.exe C:\Users\user\Downloads\temaproject\core\auto_backup.py`, `MO 30`. Почему: системный планировщик, без входа, pythonw — без окна.
10. **Автозагрузка панели** → `TemaProject_Hotkeys.lnk` в `C:\Users\user\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Startup` → `C:\Users\user\Downloads\temaproject\core\screenshot.ahk` (рабочая директория `C:\Users\user\Downloads\temaproject\core`). Почему: стандартная папка автозагрузки.

**Тупиковые ветки (чтобы будущие агенты не повторяли ошибки):**
1. `winget` (из PATH) — не найден в tool → `C:\Program Files\WindowsApps\Microsoft.DesktopAppInstaller_1.29.379.0_x64__8wekyb3d8bbwe\winget.exe`.
2. `gh auth setup-git` — ошибка "unable to find git executable in PATH" → добавить `C:\Program Files\Git\cmd` в сессионный PATH.
3. AHK VFS-пути — `& "...VFS\ProgramFilesX64\AutoHotkey\AutoHotkeyU32.exe" screenshot.ahk` → NativeCommandFailed; Start-Process на VFS-пути → InvalidOperationException → использовать алиас `C:\Users\user\AppData\Local\Microsoft\WindowsApps\AutoHotkey.exe` (работает: PID 18080).
4. `schtasks /Change` — возвращает мусор → верифицировать через `schtasks /Query /TN "AutoBackup" /V /FO LIST` ("Команда: C:\Users\user\AppData\Local\Programs\Python\Python315\pythonw.exe C:\Users\user\Downloads\temaproject\core\auto_backup.py").
5. PowerShell tool: `powershell.exe -File script.ps1` — блокируется execution policy → `-ExecutionPolicy Bypass`; сложные one-liners — "Portable shell scanner cannot analyze command: invalid-structure" → отдельные простые вызовы или временные .ps1.
6. Tray-меню: скрипт загружается и работает (PID 18080 + движок PID 11684) — визуальное подтверждение кликом по иконке не проведено — верификация на старте агента.

---

## 4. Текущее состояние, баги и «костыли»

**Работает стабильно:**
- Фоновый бэкап каждые 30 мин (Планировщик — `AutoBackup`).
- Хэш-проверка изменений — лог `backup/backup.log`.
- Git Auto-Sync (`git add .` → `git commit -m "Auto-backup: ..."` → `git push`) — без паролей.
- Ротация — последние 20 копий (актуальные: `backup_2026-11-27_19-12`, `backup_2026-11-27_20-12`, `backup_2026-11-27_20-32`; при создании 20:32 вытеснена `backup_2026-11-23_22-52`).
- AHK v2 панель (F8 → `ms-screenclip:`, Ctrl+] → `Send "^v"`; Ctrl+Alt+C → копирование `handoff/PROJECT_CONTEXT.md` в буфер обмена).
- Tray-меню (пункты: «Сделать бэкап и Push», «Открыть папку проекта», «Открыть лог бэкапа», «Справка по клавишам», «Разобрать Загрузки»).
- Автозагрузка Windows (`TemaProject_Hotkeys.lnk`).
- TG-панель `projects/sample_project` — Watchdog 24/7 + бот, порт моста `127.0.0.1:8765` слушается; кнопка `🧹 Очистить чат` и `/clean` делают глубокую очистку всей доступной истории (от текущего ID до 1), не открепляя и не пересоздавая закрепы (`pinned_card_id` + реальное `pinned_message` чата), сохраняя медиа бота. Сразу после очистки, при `/start` и смене режима показывается окно выбора только из иконок `📱` (`solo`) и `📱💻` (`full`); после `/clean` оно самоудаляется daemon-таймером через 20 с, нажатие убирает его мгновенно. Строка «Последний бэкап» отображается только в мобильном режиме `📱`; в режиме ПК — строка состояния ПК. Визитка закрепляется через `pin_chat_message(chat_id, msg_id, disable_notification=True)`, системная плашка удаляется сразу (`msg_id + 1`). Все второстепенные уведомления идут через `_send_temp_notice()` и самоудаляются за 6 с (включая `🟢 Бот перезапущен! История и дашборды сохранены.`); исходная команда `/start` удаляется daemon-таймером через 7 с. Ролики по ссылкам качаются в максимальном MP4-качестве и отправляются через `send_video(..., width, height, duration, supports_streaming=True)`. В «📝 Мои заметки» нет строки о ПК/CPU; есть сценарий идей автору (окно 20 с), кнопка «📬 Идеи сообщества» только для владельца и расширенный конвейер файлов/форматов.
- Git: branch `main`, HEAD на момент обновления контекста `03652c5` "Auto-backup: 2026-11-27 23:12" (уже включает код и тесты этой сессии); финальная фиксация контекста — через `core\push.bat`. Ранее: `c2e02a3` "feat(sample_project): note inline edit, owner idea alerts, protected link content".
- GitHub: приватный `https://github.com/pubertalBITCH/temaproject`.
- Автор: `pubertalBITCH <mixfoxrobotmin2@gmail.com>`.

**Особенности / edge cases:**
- В OpenCode-терминале: `python`/`git`/`gh` не находятся через PATH — использовать полные пути.
- `python` — AppX-алиас в WindowsApps — сейчас не работает без шима (`python.exe.alias-off` + `python.cmd`).
- TrayTip: `TrayTip("Бэкап и GitHub синхронизированы!", "TemaProject", 1)`.
- Запущенные процессы AHK: `AutoHotkey64.exe` PID 14392 (панель `screenshot.ahk`, старт 27.11.2026 15:56:40; командная строка `...\VFS\ProgramFilesX64\AutoHotkey\v2\AutoHotkey64.exe "C:\Users\user\Downloads\temaproject\core\screenshot.ahk"`).
- Реестр/PATH: пользовательский PATH Windows обновлён (`HKU\Environment\Path`).
- `.env`: `TELEGRAM_BOT_TOKEN`, `OPENAI_API_KEY`, `DEBUG=True` (секреты, без значений в документах).
- Запущенный `AutoBackup`: last run 27.11.2026 20:12:01, next run 27.11.2026 20:42:00, Last Task Result 0, Status: Ready (`schtasks /Query /TN "AutoBackup" /V /FO LIST`).
- Watchdog `sample_project` не использует `pgrep` (его нет на Windows): проверка живости — по отслеживаемому процессу и занятому порту `127.0.0.1:8765`.
- Аргументы `RunWait("C:\...pythonw.exe C:\...core\auto_backup.py")` и `Run("C:\Windows\explorer.exe C:\Users\user\Downloads\temaproject")` — согласно v2 docs (Target с параметрами).

### Изменения сессии 27/28.11.2026 — иконки выбора режима, защита закрепов при /clean, бэкап только в 📱 (58/58 тестов)

Работа выполнена по скиллу `tg-bot-architecture`: только моки в тестах, фоновые процессы через `pythonw`/`schtasks`, секреты не читались.

- **`src/bot.py` — закрепы при очистке:** `action_clean_chat()` (кнопка и `/clean`) теперь добавляет в `protected` не только `pinned_card_id`, но и ID реально закреплённого сообщения чата (`_pinned_message_id()` через `get_chat().pinned_message`). Никаких `unpin_all_chat_messages`, `_clear_stale_pins()` или переотправки визитки в пути очистки — закреп остаётся на месте мгновенно.
- **`src/bot.py` — окно выбора режима:** `mode_keyboard()` теперь содержит только `📱` (`set_solo`) и `📱💻` (`set_full`) без подписей. Единый хелпер `_send_mode_selector()` используется в `/start`, смене режима и сразу после `/clean`. После `/clean` включается `auto_delete=True`: daemon-таймер `threading.Timer(MODE_SELECTOR_TTL=20.0, self._expire_mode_selector, args=(chat_id, sent.message_id))`; ID окна пишется в `mode_selector_message_id`/`start_message_id` и в ephemeral-очередь. Нажатие `set_solo`/`set_full` вызывает `_cancel_mode_timer()`, удаляет окно мгновенно (в том числе сохранённый ID, если callback пришёл не из последнего окна), применяет режим и чистит ключи состояния.
- **`src/bot.py` — статус:** `_status_text()` показывает «• Последний бэкап: …» только при `mode == "solo"`; в `full` остаётся только строка «• ПК: CPU …, RAM …» (опрос `pc.health()` в мобильном режиме не выполняется).
- **Тесты:** `projects/sample_project/tests/test_sample_project.py` — **Ran 58 tests — OK**. Новые проверки: реальный закреп и визитка не удаляются/не открепляются при `/clean`; кнопки ровно `📱`/`📱💻` с callback-ами `set_solo`/`set_full` на старте, смене режима и после очистки; таймер 20 с удаляет окно и чистит состояние; нажатие раньше таймера отменяет таймер и удаляет окно; строка бэкапа только в `solo`. `downloads_cleaner` — **Ran 9 tests — OK**; `py_compile` `bot.py` и тестов system Python 3.15 — без ошибок.
- **Перезапуск:** `schtasks /End /TN "TgControlWatchdog"` → `Stop-Process -Force` старого `main.py` PID **5488** → `schtasks /Run /TN "TgControlWatchdog"`. Итог: ровно 1 watchdog **PID 1644** + 1 бот **PID 8952** (`pythonw.exe`), `Get-NetTCPConnection -LocalPort 8765 -State Listen` → **OwningProcess 8952**.
- **Фиксация:** код и тесты вошли в авто-коммит **`03652c5`** "Auto-backup: 2026-11-27 23:12"; контекст отправлен вручную через `core\push.bat "feat(sample_project): icon-only mode selector, pin-safe clean, solo backup line"`.

### Изменения сессии 28.11.2026 — UX редактирования заметок, доставка идей владельцу, защита контента по ссылкам (53/53 тестов)

Работа выполнена строго по скиллу `tg-bot-architecture`: только моки в тестах, фоновые процессы через `pythonw`/`schtasks`, секреты не читались.

- **`src/bot.py` — удобное редактирование заметки:** `action_manage_note()` показывает текущий текст в `<code>...</code>` (HTML `parse_mode`, копирование в буфер в 1 нажатие); `action_edit_text()` показывает текст в `<code>` и добавляет кнопку `✍️ Править в строке ввода` с `switch_inline_query_current_chat=<текст заметки>`. `on_text()` через `_strip_bot_mention()` срезает префикс `@botname ` у сообщения, пришедшего после inline-правки (имя берётся кэшированным `bot.get_me()`). Новые ключи состояния `note_editor_message_ids`: `_remember_note_editor()` / `_forget_note_editor()` удаляют окно «Управление заметкой», окно ввода и сообщение пользователя с новым текстом сразу после сохранения или удаления заметки. Подтверждение `✅ Заметка #N обновлена!` уходит через `_send_temp_notice(..., delay=EDIT_NOTICE_TTL)` с TTL **5 с**.
- **`src/config.py` / `.env.example`:** владелец бота ищется в `OWNER_CHAT_ID` → `SAMPLE_PROJECT_OWNER_CHAT_ID` → `CHAT_ID` → `TG_CHAT_ID` → `TELEGRAM_ADMIN_ID`; `CHAT_ID` добавлен в `.env.example` без секретов.
- **Идеи:** `_notify_owner_about_idea()` мгновенно шлёт в личный чат владельца `💡 Новая идея от @username:\n«...»` (текстовые и голосовые идеи; сам себе владелец уведомление не получает). Идея по-прежнему всегда пишется в `ideas_inbox.json` / `.md` и видна в `📬 Идеи сообщества` только владельцу. Пустой список теперь показывает `📭 Идей сообщества пока нет.` через `_send_temp_notice(..., delay=NO_IDEAS_TTL)` с автоудалением через **7 с**.
- **Контент по ссылкам защищён навсегда:** `_process_url()` отправляет конспекты видео и выжимки статей через новый хелпер `_send_content()` (обычное сообщение + `_track_media()` → `protected_media_ids`/`protected_message_ids`) и **не использует для них `_send_temp_notice`**. Видео — строго нативное `send_video` с реальными `width/height/duration` и `supports_streaming=True`, отправка как документа запрещена; MP3 — `send_audio`. Удаление временных файлов: `media_dl.cleanup_download()` вызывает `os.remove()` и удаляет пустую папку `downloads_media`; хелпер вызывается в `finally` `_process_url()` даже при ошибке отправки, а также внутри `download_video_mp4()` при неудачной загрузке. Нативное видео, аудио, конспекты и выжимки переживают смену действий и `/clean`.
- **Тесты:** `projects/sample_project/tests/test_sample_project.py` — **Ran 53 tests — OK** (новые: текст в `<code>` и `parse_mode=HTML`, inline-кнопка с `switch_inline_query_current_chat`, очистка `@botname`, удаление всех окон управления после сохранения/удаления, TTL 5 с, доставка текстовой/голосовой идеи владельцу и отсутствие уведомления самому себе, пустой список идей 7 с, удаление ролика с диска при падении `send_video`, удаление пустой папки загрузок, защита видео/аудио/конспекта/выжимки от `_purge_ephemeral` и `/clean`). `downloads_cleaner` — **Ran 9 tests — OK**; `py_compile` всех изменённых файлов system Python 3.15 — без ошибок.
- **Перезапуск:** `schtasks /End /TN "TgControlWatchdog"` → WMI-остановка старых процессов main/watchdog → `schtasks /Run /TN "TgControlWatchdog"`. Итог: ровно 1 watchdog **PID 16460** + 1 бот **PID 5488** (`pythonw.exe`), `Test-NetConnection 127.0.0.1:8765` → **True**.
- **Фиксация:** `core\push.bat "feat(sample_project): note inline edit, owner idea alerts, protected link content"` → коммит **`c2e02a3`**, пуш `5d484bd..c2e02a3 main -> main`.

### Изменения текущей сессии (28.11.2026) — автоудаление `/start` через 7 секунд (46/46 тестов)

- **`projects/sample_project/src/bot.py` — `on_start()`:** исходное сообщение пользователя с `/start` удаляется daemon-таймером `threading.Timer(7.0, self._delete_silently, args=(chat_id, message.message_id))` (айдентификаторы чата и сообщения берутся из входящего сообщения). Таймер не блокирует завершение процесса при рестарте через Watchdog; панель выбора режима и закреплённая визитка не затрагиваются.
- **Тесты:** `StartTestCase.test_start_command_deleted_after_7_seconds` проверяет точный вызов `Timer(7.0, ...)`, `daemon=True`, `start()` и факт удаления сообщения 97 при срабатывании; существующие тесты `/start` переведены на мок `Timer`, чтобы не плодить реальные потоки. `projects/sample_project/tests/test_sample_project.py` — **Ran 46 tests — OK**; `py_compile` `bot.py` и тестов system Python 3.15 — без ошибок.
- **Перезапуск:** `schtasks /End /TN "TgControlWatchdog"` → `Stop-Process -Force` старого `main.py` PID **8532** (WMI-проверка: pythonw-процессов нет) → `schtasks /Run /TN "TgControlWatchdog"`. Итог: ровно 1 watchdog **PID 3304** + 1 бот **PID 13504**, `Test-NetConnection 127.0.0.1:8765` → **True**.
- **Фиксация:** `core\push.bat "fix(sample_project): delete /start command after 7 seconds"`.

### Изменения сессии 28.11.2026 — временные уведомления, закреп визитки, максимальное видео (45/45 тестов)

Работа выполнена строго по скиллу `tg-bot-architecture`: только моки в тестах, фоновые процессы через `pythonw`/`schtasks`, секреты не читались.

- **`src/bot.py` — единый хелпер `_send_temp_notice(chat_id, text, delay=6.0, *, user_message_id=None, reply_markup=None)`:** отправляет второстепенное уведомление, добавляет его ID в `ephemeral_message_ids` и планирует удаление через `threading.Timer(delay, ...)` с `daemon=True`. Таймер удаляет и исходное сообщение пользователя, если оно передано. `_service(..., ttl=...)` теперь только делегирует этому хелперу (прямых `ttl=TEMP_TTL` в коде нет).
- **На хелпер переведены:** `🟢 Бот перезапущен! История и дашборды сохранены.` (`RESTART_NOTICE`), все ошибки/пустые списки (`🔍 ... ничего не найдено`, `❌ ...`), подтверждения (`📝 Заметка сохранена`, `✏️ обновлена`, `✅ Идея принята`, `🗑 Идеи сообщества очищены`, `🗑 Все заметки ... очищены`), прогресс `⏳ Обрабатываю ссылку…`, результаты ссылок (конспект/статья) и уведомление об очистке чата (с сохранением его TTL 4 с).
- **Рестарт без «висящего» зелёного сообщения:** `send_startup_message(cb)` вызывается fresh-процессом и шлёт `RESTART_NOTICE` через `_send_temp_notice`. `action_reload()` и `watchdog.BotRestartHandler.action_restart()` больше не отправляют «🟢 Бот перезагружен!» из умирающего процесса (таймер не успел бы сработать до `os._exit`/`sys.exit`).
- **Закреплённая визитка:** `on_start()` проверяет `bot.get_chat(chat_id).pinned_message` и, если визитки нет/она удалена, вызывает `_ensure_pinned_card()`: чистит старые ID закрепов, снимает старые закрепы, отправляет `ABOUT_TEXT` (вступление, команды, «💼 Другие продукты автора», `https://t.me/author_support`), пишет `pinned_card_id` в `ui_state.json`, вызывает `pin_chat_message(chat_id, msg.message_id, disable_notification=True)` и сразу `_delete_silently(chat_id, msg.message_id + 1)` — системная плашка исчезает. Если визитка уже закреплена — дубль не отправляется, закреп не снимается. `src/ui_state.py`: `protected_message_ids()` включает `pinned_card_id`, поэтому визитка переживает `/clean` и автоочистку эфемерных.
- **`src/media_dl.py` — максимальное качество:** `BEST_VIDEO_FORMAT = "bestvideo[ext=mp4][filesize<49M]+bestaudio[ext=m4a]/best[ext=mp4][filesize<49M]/best[ext=mp4]/best"`, запасной `worst[ext=mp4]/worst`. `_download_with_info()` возвращает путь + `_video_meta(info)` (приоритет `requested_downloads`, затем корень) с реальными `width`/`height`/`duration`; `download_video_mp4()` возвращает `{"path", "width", "height", "duration"}` и проверяет лимит 48 МБ.
- **`bot._process_url()`:** вертикальные ролики отправляются строго как нативное видео — `bot.send_video(..., width=..., height=..., duration=..., supports_streaming=True)`, а не документ; затем исходная ссылка пользователя и временный файл удаляются.
- **`watchdog.py`:** `BotRestartHandler.action_restart()` сохраняет состояние и завершается, не шлёт уведомление от старого процесса.
- **Тесты:** `projects/sample_project/tests/test_sample_project.py` — **Ran 45 tests — OK** (новые: закреп визитки и удаление плашки `msg_id + 1`, сохранение уже закреплённой визитки, хелпер 6 с, `🟢 Бот перезапущен!` с автоудалением, `send_video` с width/height/duration, цепочка формата 49 МБ, метаданные из `requested_downloads`, визитка при глубокой очистке). `downloads_cleaner` — **Ran 9 tests — OK**; `py_compile` изменённых файлов system Python 3.15 — без ошибок.
- **Перезапуск:** `schtasks /End /TN "TgControlWatchdog"` → `Stop-Process -Force` старого `main.py` PID **14716** (WMI-проверка: pythonw-процессов нет) → `schtasks /Run /TN "TgControlWatchdog"`. Итог: ровно 1 watchdog **PID 12292** + 1 бот **PID 8532**, `Test-NetConnection 127.0.0.1:8765` → **True**.
- **Фиксация:** `core\push.bat "feat(sample_project): temp notices, pinned card, max-quality send_video"`.

### Изменения сессии 28.11.2026 — точечный UI, идеи автору и расширенный конвейер файлов (40/40 тестов)

Работа выполнена по скиллу `tg-bot-architecture`: чистый чат, фоновые `pythonw.exe`, только моки в тестах, без чтения секретов.

- **`projects/sample_project/src/bot.py` — заметки:** в `action_show_notes()` убрана строка «• ПК: CPU … / Последний бэкап». Остаются заголовок со счётчиком (`📝 Ваши заметки: N (показано M, сортировка: …)`), список, кнопки сортировки/прослушивания/редактирования/очистки. Сводка ПК в главной панели (`_status_text()`) сохранена — требование касалось только раздела заметок.
- **Сценарий «💡 Предложить идею автору»:** кнопка на Листе 2 вызывает `action_propose_idea()` — точный текст приглашения `💡 Напишите или наговорите вашу идею для автора (окно закроется через 20 сек):`, `threading.Timer(20.0, self._expire_idea, args=(chat_id,))`. `_finish_idea()` безусловно удаляет приглашение, снимает `waiting_idea`, чистит `idea_prompt_message_id` / `idea_author` и убирает ID приглашения из очереди эфемерных; таймер отменяется при ответе. Текст или голос в течение 20 с обрабатываются **до** кнопок и общей очистки: приглашение и сообщение пользователя удаляются сразу, голос расшифровывается через `notes.transcribe_voice()` (Whisper), идея пишется в `projects/sample_project/notes/ideas_inbox.json` и `ideas_inbox.md` (дата, username/ID, текст/расшифровка, source), confirmation `✅ Идея принята и передана автору!` самоудаляется через 7 с.
- **`projects/sample_project/src/notes.py`:** новые `load_ideas_inbox()`, `save_idea_inbox(text, username, user_id, source)`, `clear_ideas_inbox()`, синхронизация Markdown; `IDEAS_JSON = notes/ideas_inbox.json`.
- **Кнопка «📬 Идеи сообщества»:** в `ℹ️ О проекте` показывается только при `is_owner(chat_id)` — строгое `str(chat_id) == str(OWNER_CHAT_ID)`. `OWNER_CHAT_ID` читается из `.env` (`OWNER_CHAT_ID` / `SAMPLE_PROJECT_OWNER_CHAT_ID`), при отсутствии — fallback на администратора бота из `.env`; добавлен в `.env.example`. По нажатию — все идеи + кнопка `🗑 Очистить идеи`; уведомление об очистке `🗑 Идеи сообщества очищены!` удаляется через 7 с. Чужим пользователям кнопка не отправляется, callback-ы `show_ideas` / `clear_ideas` отклоняются alert-ом «Доступ запрещён».
- **`projects/sample_project/src/pipeline.py` — расширенный конвейер:** изображения → JPG/PNG/WEBP/BMP/ICO/PDF (ICO уменьшается до 256×256, BMP/RGB); документы → TXT ↔ DOCX ↔ PDF (кириллица через `C:\Windows\Fonts\arial.ttf`), `MD → HTML / PDF / DOCX`, `PDF → TXT / DOCX`; таблицы → CSV ↔ JSON ↔ TXT и сборка в PDF; аудио/видео (`.ogg .oga .mp3 .wav .m4a .mp4 .mov .webm`) → MP3/WAV/OGG через `pydub` + `imageio-ffmpeg` и `🎙 Расшифровать в текст`; ZIP → безопасная распаковка в чат (только имена файлов, лимит 20), любой файл → ZIP. Импорты тяжёлых пакетов ленивые; `cleanup()` умеет удалять папки.
- **`bot.py` — чистый вывод конвейера:** `_offer_conversions()` запоминает ID исходного сообщения (`msg_<uid>`) вместе с путём файла; `action_pipe_convert()` отправляет готовый файл(ы) в `protected_media_ids`, затем удаляет **исходное сообщение пользователя и промежуточное сообщение с кнопками**, чистит ключи `file_/msg_` и временные файлы. Добавлен обработчик видеосообщений `on_video`; текст кнопки «🔄 Конвейер файлов и форматов» обновлён.
- **Тесты:** `projects/sample_project/tests/test_sample_project.py` — 40 тестов (новые: отсутствие CPU в заметках, 20-секундное автоудаление приглашения, текстовые/голосовые идеи с моками, видимость кнопки только владельцу, запрет чужим callback-ам, расширенные форматы BMP/ICO/HTML/PDF/unpack/аудио/транскрипция, удаление оригинала и панели, видео в конвейере). `.venv\Scripts\python.exe -m unittest discover -s projects/sample_project/tests` → **Ran 40 tests — OK**; `downloads_cleaner` → **Ran 9 tests — OK**; `py_compile` всех изменённых файлов system Python 3.15 — без ошибок.
- **Перезапуск:** `schtasks /End` → старый `main.py` **PID 17336** остановлен принудительно (`Stop-Process -Force`, WMI-проверка) → `schtasks /Run /TN "TgControlWatchdog"`. Итог: ровно 1 watchdog **PID 3088** + 1 бот **PID 14716** (`pythonw.exe`), `Test-NetConnection 127.0.0.1:8765` → **True**. Временные `.ps1` из `Temp\opencode` удалены.
- **Важно:** чтобы кнопка «📬 Идеи сообщества» была у конкретного человека, задайте `OWNER_CHAT_ID=<его chat_id>` в `.env` (значения секретов в документах не хранятся). Без явного значения используется `TELEGRAM_ADMIN_ID`.

### Изменения сессии 27.11.2026 (~21:40–22:10) — отказ от закрепов, тихий рестарт, 27/27 тестов

- **Старые процессы убиты и поднят ровно один комплект:** через `core/kill_tg.ps1` (временно, удалён из репозитория) остановлены PID **10420** (`main.py`) и **6248** (`watchdog.py`); затем `schtasks /End /TN "TgControlWatchdog"` → `schtasks /Run /TN "TgControlWatchdog"`. Итог: ровно 1 watchdog (PID **4388**) + 1 бот (PID **5728**), оба через `pythonw.exe`; `connect_ex(('127.0.0.1', 8765)) == 0` — мост слушается.
- **`projects/sample_project/src/bot.py`:** `pin_chat_message` в `src/` отсутствует полностью. `on_start()` теперь снимает **все** закрепы через `self.bot.unpin_all_chat_messages(chat_id)`, удаляет старые сообщения-закрепы по ID из `ui_state.json` (`pinned_card_id`, `pinned_status_id`, `pinned_visits_id`, `status_pin_id`, `pinned_message_ids`) и чистит эти ключи. При выборе `set_solo` / `set_full` сообщение «Я — бот «Пульт КОСМОДРОМ». Выберите режим работы:» удаляется сразу (`_delete_silently(chat_id, src_id)`). Дополнительно закрепы сняты **сейчас** одноразовым вызовом Telegram API (`UNPIN OK`), старые ключи закрепов удалены из рабочего `projects/notes/ui_state.json`.
- **`projects/sample_project/tests/test_sample_project.py`:** добавлен `StartTestCase` (unpin + удаление старых ID + чистка ключей); тесты режимов проверяют удаление сообщения выбора; тест очистки чата проверяет, что защищено только медиа; добавлен `keyboard_labels()` (telebot хранит кнопки словарями); адаптация проверки очистки заметок через `edit_message_text`. Прогон `.venv\Scripts\python.exe -m unittest discover -s projects/sample_project/tests` → **Ran 27 tests — OK**; `downloads_cleaner` → **Ran 9 tests — OK**.
- **Источник мигающих чёрных окон:** проверены все активные задачи (`Get-ScheduledTask`), `subprocess`-вызовы и фоновые процессы. Обе проектные задачи (`AutoBackup`, `TgControlWatchdog`) используют `pythonw.exe`; все `subprocess.run`/`Popen` в `core/auto_backup.py`, `src/pc.py`, `src/watchdog.py` уже имеют `creationflags=0x08000000`. Виновник — пункт трея «Перезапустить TG-бота» в `core/screenshot.ahk`: он дёргал `powershell.exe ... Stop-Process` (короткий `conhost.exe`), а также времена отладки сам tool-терминал OpenCode (`powershell.exe`/`git.exe` тоже мигают консолью).
- **`core/screenshot.ahk`:** `RestartTgBot()` переписан на прямой WMI-COM (`ComObject("Winmgmts:").InstancesOf("Win32_Process")` + `Terminate()`) — внешняя консоль больше не создаётся, `powershell.exe` убран.
- **`projects/sample_project/start_bot.vbs`:** теперь запускает **только watchdog.py** (он сам поднимает main.py) и через WMI проверяет, что watchdog ещё не запущен — защита от дублей по порту `127.0.0.1:8765`.
- Временные диагностические `.ps1` (`kill_tg`, `list_tasks`, `check_task`, `check_watchdog`, `all_tasks`, `check_procs`) удалены из репозитория; `core/notify.ps1` оставлен как штатный инструмент.

### Изменения сессии 28.11.2026 (устранение мерцания консольных окон `conhost.exe`)

- **`projects/sample_project/src/pc.py`** — в функцию `_run()` добавлено применение флага `creationflags=0x08000000` (`subprocess.CREATE_NO_WINDOW`) при любых вызовах `subprocess.run` на Windows. Теперь внешние утилиты (`schtasks`, `git`, `nvidia-smi`, `shutdown` и авто-бэкап) запускаются абсолютно незаметно в фоне без вспышек консольных окон.
- **`projects/sample_project/src/watchdog.py`** — в вызов `subprocess.Popen` для запуска `main.py` добавлен `creationflags=0x08000000`.
- **Планировщик задач Windows (`schtasks`)** — проверка задач `AutoBackup` и `TgControlWatchdog` подтвердила использование бесшумного интерпретатора `pythonw.exe`. Задача `TgControlWatchdog` перезапущена, порт моста `127.0.0.1:8765` успешно слушается.
- **Тесты и репозиторий:** все тесты `downloads_cleaner` (9/9) зелёные; выполнен коммит **`827dd48`** "fix(core,sample_project): add CREATE_NO_WINDOW to all subprocess calls on Windows" и отправлен в приватный GitHub-репозиторий.

- **AHK панель (auto-старт):** ярлык `TemaProject_Hotkeys.lnk` в автозагрузке (Startup) → `C:\Users\user\Downloads\temaproject\core\screenshot.ahk`. `Get-Process -Name AutoHotkey*` → один процесс `AutoHotkey64.exe` PID **14392** (старт 27.11.2026 15:56:40, PID не менялся с прошлой проверки), командная строка: `"...\VFS\ProgramFilesX64\AutoHotkey\v2\AutoHotkey64.exe" "C:\Users\user\Downloads\temaproject\core\screenshot.ahk"`.
- **Хоткеи:** F8 → `ms-screenclip:`; Ctrl+] (SC01A) → `^v`; Ctrl+Alt+B/P/L/H; **Ctrl+Alt+C (SC02E)** — копирование `handoff/PROJECT_CONTEXT.md` в буфер обмена.
- **Планировщик (AutoBackup):** `schtasks /Query /TN "AutoBackup" /V /FO LIST` — Status: **Ready**; Last Run **27.11.2026 20:12:01**, Next Run **27.11.2026 20:42:00**, Last Result **0**; Repeat: Every 0 Hour(s), 30 Minute(s); команда `C:\Users\user\AppData\Local\Programs\Python\Python315\pythonw.exe C:\Users\user\Downloads\temaproject\core\auto_backup.py`.
- **Бэкапы:** 20 копий в `backup/` (последние `backup_2026-11-27_19-12`, `backup_2026-11-27_20-12`, `backup_2026-11-27_20-32` — 56 файлов; при ротации вытеснена `backup_2026-11-23_22-52`); лог `backup/backup.log` — 20:12 «нет изменений для отправки в GitHub», 20:32 создание копии и коммит `Auto-backup: 2026-11-27 20:32`; `.last_hash` = `ce9a57bd0c04d…833a88e7400`.
- **TG-панель:** Watchdog PID **12376** (`pythonw ...\src\watchdog.py`, старт 20:23:18; задача `TgControlWatchdog` — Status: Running) + бот PID **10420** (`pythonw ...\src\main.py`, старт 20:23:22); `Test-NetConnection 127.0.0.1:8765` → **True**. `ui_state.json` (`projects/notes/`): `mode=full`, `start_message_id=109`, `pinned_card_id=110`, `pinned_status_id=112`, `protected_media_ids=[117]`, `menu_message_id=120`, `notes_message_id=119`, `ephemeral_message_ids=[120]` (старые ключи при загрузке мигрируют автоматически).
- **Git:** `git status --porcelain` → ` M projects/notes/ui_state.json` (runtime-состояние бота, записано после авто-бэкапа 20:32; код бота и тесты уже закоммичены); HEAD **`b2103f0`** "Auto-backup: 2026-11-27 20:32". Ранее в этой сессии изменения отправлены вручную коммитом `8b72a09` через `core\push.bat`.
- **Статус базы:** в рабочем состоянии — бэкап каждые 30 мин, GitHub Auto-Sync активен; AHK панель запущена (PID 14392); TG-бот и Watchdog работают после рестарта 20:23, порт моста слушается; тесты `sample_project` — 26/26 OK.

### Изменения сессии 27.11.2026 (~20:20–20:41) — глубокая очистка всей истории чата

Работа выполнена строго по скиллу `tg-bot-architecture` (`.opencode/skills/tg-bot-architecture/SKILL.md`): режим чистого чата, закрепы и медиа не удаляются, фоновые процессы только через `pythonw`/`schtasks`.

- **`projects/sample_project/src/bot.py`** — `action_clean_chat` (одновременно кнопка `🧹 Очистить чат` и команда `/clean`, роутинг без отдельной функции) переписан под глубокую очистку:
  - полный обратный цикл `for mid in range(current_message_id, 0, -1):` от текущего сообщения до `1`; Telegram API сам пропускает сообщения старше 48 часов;
  - строго пропускаются `pinned_card_id`, `pinned_status_id`, все ID из `protected_media_ids` и **новое активное меню** (оно отправляется после цикла, его ID больше текущего); старое Колесо команд, наоборот, удаляется как часть истории;
  - каждый `delete_message` обёрнут в `try...except Exception: pass`; раз в 20 фактических удалений — `time.sleep(0.03)` против flood-limit (новые константы `CLEAN_BATCH = 20`, `CLEAN_PAUSE = 0.03`);
  - новое уведомление `🧹 Вся доступная история чата (до 48 ч) очищена!` с автоудалением через `CLEAN_NOTICE_TTL = 4.0` сек; внизу переотправляется свежее Колесо команд и сохраняется через `_remember_menu`.
  - старая логика (только от `start_message_id`, `collect_message_ids`, отдельное удаление меню) удалена; комментарий константы обновлён.
- **`projects/sample_project/tests/test_sample_project.py`** — `CleanChatTestCase` обновлён (тест `test_clean_chat_deep_history_keeps_pins_and_media`): сообщения с малыми ID **до `/start`** (1, 5, 9) удаляются; ошибки удаления ID 15/18 не прерывают проход; закрепы 11/12 и медиа 13/14 остаются; проверен обратный порядок (первый удалённый ID = текущий 45); проверены 2 вызова `sleep(0.03)` при 41 удалении; новый текст уведомления и таймер 4 с; новое меню записано в `ui_state.json`.
- **Прогон тестов:** `C:\Users\user\AppData\Local\Programs\Python\Python315\python.exe -m unittest discover -s projects/sample_project/tests -v` → **Ran 26 tests — OK** (1.139 c).
- **Перезапуск:** `schtasks /End /TN "TgControlWatchdog"` → `Stop-Process` старого main → `schtasks /Run /TN "TgControlWatchdog"` → Watchdog PID **12376**, бот PID **10420**, `Test-NetConnection 127.0.0.1:8765` → **True**.
- **Git/GitHub:** `cmd /c core\push.bat "fix(sample_project): deep clean chat history from current id to 1"` → коммит **`8b72a09`** (20:23:44), пуш `b03780b..8b72a09 main -> main`. Затем плановый авто-бэкап 20:32 создал коммит **`b2103f0`** "Auto-backup: 2026-11-27 20:32" (изменения `projects/notes/ui_state.json`) и новую копию `backup_2026-11-27_20-32`.
- **Итог:** `git status --porcelain` на момент проверки 20:41 — только ` M projects/notes/ui_state.json` (runtime-состояние бота, появилось после авто-бэкапа; при следующем бэкапе уйдёт само).

### Изменения сессии (27.11.2026, ~19:40–19:50) — надёжная очистка чата и починка Watchdog

- **`projects/sample_project/src/ui_state.py`** — новые ключи состояния: `start_message_id`, `pinned_card_id` (Закреп №1), `pinned_status_id` (Закреп №2), `menu_message_id` (актуальное Колесо команд), `protected_media_ids` (медиа, отправленные ботом). Автомиграция старых ключей `pinned_visits_id` → `pinned_card_id`, `status_pin_id` → `pinned_status_id`. Хелперы: `set_message_id`, `get_message_id`, `add_protected_media` (лимит 500 ID), `collect_message_ids` (все ID сообщений из `ui_state.json`, без ID заметок/файлов/ссылок).
- **`projects/sample_project/src/bot.py`:**
  - `/start` сохраняет `start_message_id`; все отправки панели обновляют `menu_message_id`; скриншоты, видео, аудио, документы, ZIP и «Архив дня» регистрируются в `protected_media_ids`.
  - `action_clean_chat` (кнопка `🧹 Очистить чат` и `/clean`) полностью переписан: перебор ID от `start_message_id` до текущего сообщения + все сохранённые ID; каждый `delete_message` в `try/except Exception: pass`; пропуск `pinned_card_id`, `pinned_status_id`, `protected_media_ids`; старое меню удаляется, внизу отправляется свежее; подтверждение `🧹 Чат очищен!` автоудаляется через `threading.Timer(4.0)`.
  - Закрепы теперь пишутся в `pinned_card_id`/`pinned_status_id` (старые ключи вычищаются).
- **`projects/sample_project/src/watchdog.py`** — исправлена причина, по которой бот не поднимался: `ROOT` был `parents[2]` (каталог `projects`) и указывал на несуществующий `projects\projects\...\main.py` → теперь `parents[3]` (корень temaproject). Проверка `pgrep` (отсутствует на Windows) заменена: отслеживание собственного `Popen` + проверка занятости порта `127.0.0.1:8765`; `start_main()` запускает с `cwd=ROOT`.
- **`projects/sample_project/tests/test_sample_project.py`** — добавлен `CleanChatTestCase`: обычные сообщения удаляются, цикл продолжается после ошибок удаления двух ID, закрепы и медиа остаются, подтверждение уходит с таймером 4 с, новое меню сохраняется. Прогон: `C:\Users\user\AppData\Local\Programs\Python\Python315\python.exe -m unittest discover -s projects/sample_project/tests -v` — **Ran 4 tests — OK** (`.venv` не подходит: нет `yt_dlp`).
- **Перезапуск:** `schtasks /Run /TN "TgControlWatchdog"` (после `schtasks /End`); Watchdog PID 3960 поднял бота PID 5144. Проверен авто-подъём: после `Stop-Process` старого main Watchdog сам запустил новый процесс; `watchdog._is_running()` → True.
- **Git:** изменения `ui_state.py` и тестов уже вошли в HEAD `9d7829d`; незакоммичены `bot.py` и `watchdog.py`.

### Изменения сессии 25.11.2026 (~16:20–16:29) — первый прикладной проект `downloads_cleaner`

- **Создан `projects/downloads_cleaner/`** (через `C:\Users\user\AppData\Local\Programs\Python\Python315\python.exe core/new_project.py downloads_cleaner`): структура `cleaner.py`, `src/main.py`, `src/utils.py`, `tests/`, `docs/notes.md`, `README.md`.
- **`projects/downloads_cleaner/cleaner.py`** — умный сортировщик папки «Загрузки» (только стандартная библиотека: `pathlib`, `shutil`, `argparse`, `logging`):
  - Целевая папка по умолчанию `Path.home() / "Downloads"` (+ флаг `--target`).
  - Жёсткие исключения (без учёта регистра): папка `temaproject` и файлы внутри неё, любые подпапки корня `Downloads` и сами папки-категории, `desktop.ini`, файлы `.lnk`, недокачанные файлы браузеров (`.crdownload`, `.part`, `.tmp`, `.opdownload`).
  - Категории: Архивы (`.zip`, `.rar`, `.7z`, `.tar`, `.gz`, `.iso`), Медиа (`.jpg`, `.jpeg`, `.png`, `.gif`, `.webp`, `.svg`, `.mp4`, `.mkv`, `.avi`, `.mov`, `.mp3`, `.wav`, `.ogg`), Документы (`.pdf`, `.doc`, `.docx`, `.xls`, `.xlsx`, `.ppt`, `.pptx`, `.txt`, `.md`, `.csv`, `.rtf`, `.djvu`, `.epub`), Софт (`.exe`, `.msi`, `.bat`, `.cmd`, `.ps1`, `.apk`, `.dmg`, `.deb`), Торренты (`.torrent`), Прочее (всё остальное).
  - Дубликаты: суффиксы `_1`, `_2`…; `shutil.move` обёрнут в `try/except (PermissionError, OSError)` — занятые файлы пропускаются с warning; CLI: `--dry-run` (предпросмотр без переноса).
  - `src/main.py` — точка входа, вызывает `cleaner.main()`.
- **Автотесты** `projects/downloads_cleaner/tests/test_cleaner.py` (`unittest` + `tempfile.TemporaryDirectory`): 9 тестов — раскладка по всем категориям + «Прочее», дубликаты (`_1`), `dry_run=True` (ничего не перемещено), неприкосновенность `temaproject` (любой регистр) + файлов внутри, `.crdownload`/`.lnk` и др., папки-категории, прямые проверки `get_category`. Прогон: `C:\Users\user\AppData\Local\Programs\Python\Python315\python.exe -m unittest discover -s projects/downloads_cleaner/tests` — **Ran 9 tests — OK**.
- **`core/screenshot.ahk`** — добавлены пункт меню `A_TrayMenu.Add("Разобрать Загрузки", SortDownloads)` и функция `SortDownloads()` (запуск `C:\Users\user\AppData\Local\Programs\Python\Python315\pythonw.exe C:\Users\user\Downloads\temaproject\projects\downloads_cleaner\cleaner.py`, после успеха `TrayTip("КОСМОДРОМ", "Загрузки разобраны по категориям!", 1)`). Панель перезапущена через алиас `AutoHotkey.exe` (согласно ADR #3 — запуск через VFS-путь не работает, нужен алиас).
- **Тестовый прогон `cleaner.py --dry-run` на реальных Загрузках** (`--target C:\Users\user\Downloads`): файлы не перемещены, категорий не создано. Найдено 24 файла → план: Софт — `Battle.net-Setup.exe`, `Cloudflare_WARP_2026.8.2115.0.msi`, `FixSecHealth_Admin.ps1`, `InstallDefenderEngine.ps1`, `jre-8u51-windows-x64.exe`, `MSIAfterburnerSetup466.exe`, `opencode-desktop-win-x64.exe`, `Radmin_VPN_2.0.4899.9.exe`, `tightvnc-2.8.85-gpl-setup-64bit.msi`, `TLauncher-Installer-1.9.5.4.exe`, `uTorrent_Classic.windows.exe`, `vpnka-setup.exe`, `windhawk_setup.exe`, `Yandex.exe`; Архивы — `MC_Eternal_2_rus_1_3_nekolands.zip`, `scrcpy-win64-v5.0.1.zip`; Медиа — `preview.gif`, `VID_20260128014900.gif`; Прочее — `project.json`, `scene.pkg`, `source.url`, `Покупка вилспинов.ahk`, `Фарм 2.ahk`.

**Изменения сессии 25.11.2026 (~14:45–14:55, закоммичено в GitHub как `9c6108a` "Auto-backup: 2026-11-25 13:42"):**

- **`core/notify.ps1`** — переписан: нативный WinRT Toast (`Windows.UI.Notifications.ToastNotificationManager`, AppID `{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe`, шаблон `ToastText02`). Типы явно загружены в PS 5.1 через `[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null` (проверено в терминале). Тексты строк через `SelectSingleNode("//text[1]").InnerText` и `("//text[2]")`. Показ — `CreateToastNotifier($AppId).Show(ToastNotification::new($doc))`. Скрипт тестирован: `powershell.exe -NoProfile -ExecutionPolicy Bypass -File core\notify.ps1` — exit 0, ошибок нет; debug-запуск подтвердил выполнение `Show` ("SHOWN").
- **`core/auto_backup.py`** — удалены `show_windows_toast()` и `POWERSHELL_CMD` и вызов `show_windows_toast("TemaProject", "Авто-бэкап отправлен в GitHub")` в `git_sync()` — 30-минутный бэкап работает тихо (`python -c "import ast; ast.parse(...)"` — syntax OK).
- **`core/push.bat`** — удалён вызов `notify.ps1` (файл возвращён к исходному: `git add .` → `git commit` → `git push`).
- **`core/screenshot.ahk`** — `BackupAndPush` возвращён к стандартному поведению: `RunWait(pythonw.exe auto_backup.py)` → `TrayTip("Бэкап и GitHub синхронизированы!", "TemaProject", 1)`; добавленная мной `GitRepoHasChanges()` удалена. Проверено с движком AHK: процесс запускается (PID 12840, верифицирован и завершён по PID — версия на VFS-пути не запускается, использована алиас-версия).
- **`C:\Users\user\.config\opencode\opencode.json`** — `commands.handoff.template` дополнен: в самом конце (после `cmd /c core\push.bat "Handoff: обновление контекста сессии"`) добавлен запуск: `powershell -NoProfile -ExecutionPolicy Bypass -File core\notify.ps1 -Title "TemaProject: Handoff" -Message "Контекст сохранён и отправлен в GitHub"`. JSON валиден (`ConvertFrom-Json`).

---

### Изменения сессии 27.11.2026 (финальное ТЗ `projects/sample_project`, 100% пунктов 1–5)

- **`src/ui_state.py`** —(new) ключ `ephemeral_message_ids` (лимит 200) + хелперы `get_ephemeral_ids()`, `add_ephemeral()`, `clear_ephemeral()`, `pop_ephemeral()`, `protected_message_ids()`. В защиту включены `pinned_card_id`, `pinned_status_id`, `menu_message_id`, `protected_media_ids`, `pinned_message_ids`.
- **`src/bot.py`** — авто-режим «Без мусора в чате»: `_purge_ephemeral(chat_id, keep)` вызывается при каждом callback и каждой команде/сообщении; старые сервисные ответы, команды пользователя (`/start`, `/menu`, «ок») и старые панели удаляются, закрепы/медиа/активное меню сохраняются. `🔄 Перезагрузить бота` очищает очередь и завершает процесс через `os._exit(0)` (Watchdog поднимает заново). Исправлены: отсутствующий `import datetime`, порядок аргументов `edit_message_text` в `_status_updater`, останов updater'а при смене закрепа, двойное подтверждение удаления всех заметок, двойная очистка меню.
- **`src/media_dl.py`** —(Er) `extract_url()` / `detect_intent()` с триггерами «конспект|текст» → конспект, «аудио|mp3» → MP3, видео → MP4 до 48 МБ (`best[filesize<48M]` → fallback `worst`, проверка размера), статья → trafilatura + fallback BeautifulSoup. Ленивые импорты, `ffmpeg_location` от `imageio-ffmpeg`. `make_video_summary()` → `faster-whisper` (int8, ru) через `notes.transcribe_voice()` → структурированный конспект → заметка «🎬 Конспект». Исходное сообщение со ссылкой удаляется после обработки.
- **`src/notes.py`** — `transcribe_voice()` теперь пробует `faster_whisper.WhisperModel("tiny", device="cpu", compute_type="int8", language="ru", vad_filter=True)` и при отсутствии/ошибке падает на `openai-whisper`. faster-whisper **не ставится на Python 3.15** (нет wheel у `av`, сборка Cython падает) — работает fallback.
- **`src/pipeline.py`** —(fully) универсальный конвейер: `available_formats()` и `convert()` для JPG/PNG/WEBP/PDF, TXT↔DOCX↔PDF (fpdf2 + `C:\Windows\Fonts\arial.ttf`, кириллица подтверждена обратным извлечением через PyMuPDF), CSV↔JSON↔TXT, ZIP; подбор кодировки UTF-8/CP1251; очистка временных файлов. Imports ленивые (модуль грузится и без тяжёлых пакетов).
- **`src/bot.py`** —(fully) для любого документа/фото бот предлагает инлайн-кнопки доступных форматов; результат отправляется в `protected_media_ids`, исходник и промежуточные файлы удаляются. В `📝 Мои заметки` добавлены кнопки `▶️ Прослушать #N` (отправляют исходный `.ogg`, медиа защищено). Два режима заметок (актуальность/категории), редактирование отдельной заметки, редактирование через моки.
- **`projects/sample_project/requirements.txt`** — добавлены `fpdf2==2.9.0`, `faster-whisper>=1.1.0`, `beautifulsoup4>=4.12.0` (уже были yt-dlp, trafilatura, pymupdf, python-docx). В `.venv` доустановлены `python-docx 1.2.0`, `fpdf2 2.9.0`, `yt-dlp`, `beautifulsoup4`; в системный Python 3.15 — `fpdf2 2.9.0`, `beautifulsoup4 4.15.0` (там запускается бот через Watchdog).
- **`tests/test_sample_project.py`** — переписан: 26 тестов (режимы Mobile/PC, расчёт электроэнергии, два режима заметок, редактирование, двойное подтверждение, таймер 7 с, автоочистка эфемерных ID, 4 сценария ссылок + лимит 48 МБ, конвертации с кириллицей, очистка чата). Прогон: `.venv\Scripts\python.exe -m unittest discover -s projects/sample_project/tests` → **Ran 26 tests — OK**, без сети.
- **Перезапуск:** `schtasks /End /TN "TgControlWatchdog"` → Stop-Process старого main (PID 5144) → `schtasks /Run /TN "TgControlWatchdog"` → Watchdog PID **17212**, бот PID **15468**, `Test-NetConnection 127.0.0.1:8765` → **True**.
- **Известное ограничение:** `faster-whisper` на Python 3.15 не устанавливается (зависимость `av` собирается из исходников и падает) — включён и проверен fallback на `openai-whisper`.

---

### Изменения текущей сессии (28.11.2026) — модульный рефакторинг `src/` (58/58 + 9/9 тестов)

Работа выполнена по скиллу `tg-bot-architecture`: только моки в тестах, фоновые процессы через `pythonw`/`schtasks`, секреты не читались.

- **Новая модульная карта `projects/sample_project/src/`** (экономия токенов при правках — агент открывает маленький файл вместо `bot.py` на 1511 строк):
  - `config.py` — секреты через `core.config`, таймауты (`TEMP_TTL=5`, `MEDIUM_TTL=7`, `LONG_TTL=20`, `TEMP_NOTICE_TTL=6`, `CLEAN_NOTICE_TTL=4`), пути `NOTES_DIR`/`TMP_DIR`, тексты `ABOUT_TEXT`, `HELP_TEXT`, `IDEA_*`, `RESTART_NOTICE`.
  - `ui/keyboards.py` (новый пакет `ui/`) — все клавиатуры: Лист 1/2 и 2/2 для `solo`/`full`, иконки `📱`/`📱💻`, панели заметок/конвейера/питания/идей, `KEYBOARD_ACTIONS` и `CONFIRM_WORDS`.
  - `ui/cleaner.py` — единый менеджер чистоты чата: `_delete_silently`, `_send_temp_notice`, `_schedule_delete`, `_purge_ephemeral`, `_pinned_message_id`, `_ensure_pinned_card`, `_apply_mode`, `_send_mode_selector`, глубокая `/clean` с защитой закрепов и медиа.
  - `handlers/notes_handler.py` (новый пакет `handlers/`) — заметки (2 режима сортировки, `<code>`, inline-правка через `switch_inline_query_current_chat`, `.ogg`, двойное подтверждение 7 с, `/find`) и идеи автору (окно 20 с, inbox, доставка владельцу).
  - `handlers/media_handler.py` — ссылки: конспект/MP3/нативное `send_video` максимального качества/выжимки статей, `_send_content` с защитой результата и гарантированная очистка файлов в `finally`.
  - `handlers/pipeline_handler.py` — приём документа/фото/видео, кнопки форматов, `_offer_conversions`, `action_pipe_convert` с удалением исходника и панели.
  - `handlers/pc_handler.py` — CPU/RAM/электроэнергия, скриншот, бэкап/GitHub, разбор Загрузок, внешний IP, таймер выключения, `_last_backup_text`, `_status_text`.
  - `notify_server.py` — дополнительно `start_push_server()` и `try_lock_port()` (защита от дублей по порту 8765).
- **`bot.py` — тонкий фасад-оркестратор: 187 строк** (было 1511). `CosmosBot` наследует миксины (`KeyboardsMixin`, `CleanerMixin`, `NotesHandlerMixin`, `MediaHandlerMixin`, `PipelineHandlerMixin`, `PcHandlerMixin`), поэтому **все публичные методы/атрибуты сохранены**; в файле остались только `__init__`, `_panel_text`, `on_text`, `on_callback`, `build_bot`, `send_startup_message`, `main` и реэкспорт констант/модулей для совместимости тестов. `main.py` и Watchdog работают без изменений.
- **Совместимость с тестами:** модули импортируют те же объекты (`config`, `pc`, `notes`, `ui_state`, `media_dl`, `pipeline`) и глобальные `threading`/`time`/`os`, которые тесты патчат через `src.bot.*`; все 58 тестов проходят без правки тестов.
- **Проверка:** `.venv\Scripts\python.exe -m unittest discover -s projects/sample_project/tests` → **Ran 58 tests — OK** (и system Python 3.15 → 58 OK); `downloads_cleaner` → **Ran 9 tests — OK**; `compileall` и импорт `src.bot` system Python — без ошибок.
- **Обновлён `.opencode/skills/tg-bot-architecture/SKILL.md`** — добавлена таблица модульной карты и правила (новую кнопку — в `keyboards.py`, TTL/текст — в `config.py`, бизнес-логику — в обработчики, `bot.py` ≤ 200 строк).
- **Перезапуск:** `schtasks /End /TN "TgControlWatchdog"` → `Stop-Process -Force` ста
- **Перезапуск:** `schtasks /End /TN "TgControlWatchdog"` → старый бот PID **2044** остановлен → `schtasks /Run /TN "TgControlWatchdog"`. Итог: watchdog **PID 13072** + бот **PID 3384** (`pythonw.exe`), `Get-NetTCPConnection -LocalPort 8765 -State Listen` → **OwningProcess 3384**; ровно 1 бот-процесс sample_project.

### Изменения сессии 28.11.2026 — multi-user изоляция, Linux/mobile-guard, token-economy контракты (64/64 тестов)

Работа выполнена по скиллу `tg-bot-architecture`: тесты только с моками, фоновые процессы через `pythonw`/`schtasks`, секреты не читались.

- **Per-user изоляция данных:** `notes.json`, `notes.md`, `ui_state.json`, `ideas_inbox.*`, голосовые `.ogg` и временные файлы изолированы по `user_id` в `projects/sample_project/notes/users/<user_id>/`. `src/config.py`: `USERS_DIR`, `user_dir()`, `is_owner_user()`, `pc_mode_allowed()`, `migrate_owner_data()` — при первом обращении владельца (`OWNER_CHAT_ID`/`CHAT_ID` из `.env`) legacy-данные из `projects/sample_project/notes/` копируются в `users/<owner_id>/`, `audio_path` в заметках переписывается на user-dir, создаётся маркер `.migrated`. `ui_state.py`/`notes.py` принимают `user_id`; `user_id=None` сохранён для совместимости/тестов.
- **Режим ПК только owner+Windows:** `IS_WINDOWS = (sys.platform == "win32")` в `config.py`. `pc_mode_allowed(user_id)` разрешает `📱💻` только владельцу на Windows. В `ui/cleaner.py` не-owner/non-Windows принудительно нормализуются в `solo`, селектор режима показывает `📱💻` только owner+Windows; `ui/keyboards.py` скрывает PC-кнопки; `handlers/pc_handler.py` и callback `set_full` в `bot.py` отклоняют PC-действия не-owner/non-Windows.
- **Linux/mobile guard:** Windows-зависимые вызовы изолированы в `pc.py` (`schtasks`, backup/clean downloads, screenshot, shutdown; `nvidia-smi` best-effort; PIL импортируется лениво/без падения на Linux). Бот в `📱` режиме на Linux не должен падать при импорте/выполнении Windows-веток.
- **Token-economy:** длинные тексты/шаблоны вынесены в `src/texts.py`, `config.py` реэкспортирует их для совместимости. В первых 15–20 строках модулей `src/` добавлены docstring-контракты (назначение, публичные функции, формат входа/выхода, побочные эффекты): `config.py`, `texts.py`, `ui/keyboards.py`, `ui/cleaner.py`, `handlers/{notes,media,pipeline,pc}_handler.py`, `bot.py`, `media_dl.py`, `pipeline.py`, `pc.py`, `notify_server.py`, `utils.py`, `ui_state.py`, `notes.py`. Скилл `.opencode/skills/tg-bot-architecture/SKILL.md` обновлён: перед правкой читать `src/texts.py` и первые 25 строк целевого модуля.
- **Автотесты:** добавлены `MultiUserIsolationTestCase`, `PcModeAccessTestCase`, `OwnerMigrationTestCase` (изоляция заметок/state по 2 user_id, маршрутизация по `from_user`, запрет PC для обычного пользователя и при `IS_WINDOWS=False`, отсутствие PC-кнопок, миграция owner legacy данных/`audio_path`). `.venv\Scripts\python.exe -m unittest discover -s projects\sample_project\tests -q` → **Ran 64 tests — OK**; `downloads_cleaner` → **Ran 9 tests — OK**.

## 5. Бэклог и следующие шаги

**Идеи пользователя (TBD — ожидается ввод):** Пользователь сказал: "Я дам тебе зелёный свет, и мы внедрим твои собственные идеи по улучшению и автоматизации этой системы, и только после этого — старт первых проектов в projects/".
- Следующий шаг: внедрение собственных идей по улучшению/автоматизации базовой системы (core/, backup, git_sync, schtasks, AHK панель).
- После идей: старт первых проектов в `projects/` через `core/new_project.py`.

**Отложенные согласования:**
- Верификация tray-меню: правый клик по зелёной иконке H — проверка 4 пунктов вручную.
- Возможно: обновление README.md после изменений архитектуры.

**Чекпоинт прогресса (для эстафеты между агентами):** Вся базовая инфраструктура и гибридная архитектура реализованы и протестированы (~10 шагов диалога). Далее — идеи пользователя, затем проекты в projects/. Для продолжения передайте другому агенту этот документ как системный контекст.

---

## 6. Промт-шаблоны для внедрения идей пользователя

Чтобы внедрить идею проекта (после выбора из бэклога):

```
Проверь бэлог в PROJECT_CONTEXT.md → выбери 1 идею из раздела "Идеи пользователя" → создай проект в projects/<имя>/ согласно классической структуре (src/main.py с импортом core.config и стартовой функцией main(), src/utils.py, tests/test_main.py, docs/notes.md, README.md) → выполни задачу в терминале через `python core/new_project.py <имя>` → проверь результат через `python -m unittest discover -s projects/<имя>/tests` → напиши об результате.
```

Если нужна реализация базового инструмента (например, новый скрипт в `core/`):

```
Реализуй в core/ новый системный скрипт <название> согласно актуальной архитектуре: ROOT_DIR = Path(__file__).resolve().parent.parent, использование shutil.which("git") с запасным путём r"C:\Program Files\Git\cmd\git.exe", subprocess.run(..., creationflags=subprocess.CREATE_NO_WINDOW, capture_output=True, check=False), логирование в backup/backup.log через logging.RotatingFileHandler(500 КБ, 1 резервный), исключения: backup/, .git/, .venv/, __pycache__/, и т.п. — проверь командой `& "C:\Users\user\AppData\Local\Programs\Python\Python315\python.exe" <путь>`.
```
