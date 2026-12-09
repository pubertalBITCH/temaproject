---
name: tg-bot-architecture
description: Архитектурные правила, антиспам-режим чистого чата и запуск Windows-процессов для projects/tg_control
---

# Скилл tg-bot-architecture

## 🟢 Зелёный режим — приоритет №1 (жёсткий)

- Признак: правка 1–2 констант, текста, кнопки, таймера или локального бага в `projects/tg_control`. Этот блок перекрывает остальные разделы скилла; те — только для 🔴/архитектуры.
- **НЕ ИМЕЕТ ПРАВА**: читать `handoff/REPO_MAP.md`, `handoff/PROJECT_CONTEXT.md`, `src/texts.py`, обновлять `README.md`/`handoff/PROJECT_CONTEXT.md`, запускать полный `python core/run_tests.py` (все тесты), делать `Glob`/`Grep` по всему дереву.
- Строгий маршрут (максимум 5–7 вызовов инструментов):
  1. Прочитать `handoff/SYMBOLS.md` **или сразу целевой файл, если путь указан в запросе**.
  2. Внести правку в 1–2 целевых файла.
  3. Запустить **только точечный тест** (`python -m unittest ... -k ИмяКласса`) и сделать `git commit` + `git push` в `projects/tg_control`.
- Полный прогон, витрины и `python core/push.py` — только по явному запросу пользователя. Вызывать этот скилл в 🟢 не требуется.

## Цель
Формировать архитектурные правила для проекта `projects/tg_control` (Тег-контроль TG-панели), чтобы новые агенты понимали и не повторяли ошибки предыдущих этапов.

## Карта модулей `projects/tg_control/src/` (только 🔴/архитектура)

После модульного рефакторинга **не читай `bot.py` целиком** — он тонкий роутер (~187 строк).
Открой нужный маленький файл:

| Задача | Файл | Что там |
| --- | --- | --- |
| Таймауты, тексты, пути, `.env` | `src/config.py` | `TEMP_TTL`/`MEDIUM_TTL`/`LONG_TTL`, `ABOUT_TEXT`, `HELP_TEXT`, `IDEA_*`, `NOTES_DIR`, `TMP_DIR` |
| Подписи и клавиатуры | `src/ui/keyboards.py` | Лист 1/2 и 2/2 (solo/full), `📱`/`📱💻`, панели заметок/конвейера/питания; `KEYBOARD_ACTIONS`, `CONFIRM_WORDS` |
| Чистота чата, закрепы, `/clean` | `src/ui/cleaner.py` | `_delete_silently`, `_send_temp_notice`, `_purge_ephemeral`, `_pinned_message_id`, `_ensure_pinned_card`, режимные таймеры, глубокая очистка |
| Заметки, идеи, поиск | `src/handlers/notes_handler.py` | сортировка, `<code>`-правка, inline-редактирование, `.ogg`, двойное подтверждение (7 с), `/find`, идеи автору |
| Проекты (все пользователи) | `src/handlers/projects_handler.py` | TZ.md/TZ_initial.md/TZ_prev.md, откаты по подтверждению, ZIP, Path Jail по `user_id` |
| Ссылки | `src/handlers/media_handler.py` | конспект/MP3/нативное `send_video` (макс. качество), выжимки статей, очистка файлов в `finally`, защита контента |
| Конвейер файлов | `src/handlers/pipeline_handler.py` | приём документа/фото/видео, кнопки форматов, удаление исходника после конвертации |
| Режим ПК и статус | `src/handlers/pc_handler.py` | CPU/RAM/температура/электроэнергия, скриншот, бэкап, Загрузки, IP, выключение, `_status_text` |
| Маршрутизация и запуск | `src/bot.py` | `CosmosBot` (наследник миксинов), `on_text`, `on_callback`, `build_bot`, `main` (рестарт молчит) |

Правила рефакторинга:

- Все обработчики — **миксины**: публичные методы остаются на `CosmosBot`, поэтому 58 тестов и импорты не ломаются.
- Модули импортируют **те же объекты** (`config`, `pc`, `notes`, `ui_state`, `media_dl`, `pipeline`) и глобальные `threading`/`time`/`os`: тесты патчат их через `src.bot.*`.
- Новую кнопку добавляй в `ui/keyboards.py` и `KEYBOARD_ACTIONS`, а не в `bot.py`; новый TTL/текст — в `config.py`.
- Роутер остаётся тонким: бизнес-логика в обработчиках, `bot.py` — не более 200 строк.

## Основные правила

1. **Защита от дублей процессов по порту `127.0.0.1:8765`**
   - Перед запуском бота проверяйте, занят ли порт: `python -c "import socket; s=socket.socket(); s.bind(('127.0.0.1', 8765)); s.close()"` — если `OSError`, порт свободен.
   - Если занят — бот возвращает код `1` и не создаёт новый процесс.
   - Используйте `schtasks /Create /tn "AutoBackup" /tr "pythonw.exe C:\\Users\\user\\Downloads\\temaproject\\core\\auto_backup.py" /sc wait /stop` для фонового рестарта.

2. **Запуск фоновых процессов в Windows отвязанно от терминала**
   - Все скрипты запускаются через `pythonw.exe` (тихий режим) или через `schtasks` (Task Scheduler).
   - В `start_bot.vbs` добавьте прямую вызовку `pythonw.exe src\main.py` и отдельную задачу `schtasks /Create /tn "Watchdog" /tr "C:\\Users\\user\\AppData\\Local\\Programs\\Python\\Python315\\pythonw.exe C:\\Users\\user\\Downloads\\temaproject\\projects\\tg_control\\src\\watchdog.py"` с `RunOnce`/`RunWait`.
   - Не используйте `cmd /c` или `runas` — они блокируют терминал.

3. **Режим чистого чата (anti-spam)**
   - При сохранении текстовой/голосовой заметки бот отправляет подтверждение (например, «📝 Заметка сохранена»). Через `threading.Timer(7.0, ...)` (daemon) оно автоматически удаляется после 7 секунд. TTL и тексты — в `src/config.py`, вызов — в `src/ui/cleaner.py`.
   - Закреплённые дашборды (`pin_chat_message`) никогда не удаляются при очистке.
   - Медиафайлы (`.ogg`, `.png`, `.jpg`…) сохраняются в чат и остаются даже при очистке мусора.
   - Подтверждения заметок удаляются через фоновый таймер, а не сразу.

## Задачи для tg_control

- Текст закреплённой Визитки — финальный авторский текст в `src/texts.py:ABOUT_TEXT`, единый для `solo`/`full`; реэкспортируется через `config.ABOUT_TEXT` и обновляется через `_sync_card_keyboard()`.
- Список команд панели: `main.py`, `backup.py`, `clean_downloads()`, `take_screenshot()`, `send_push()`, `notes.save_text_note()`, `pc.health()`, `notify_server.start_notify_server()`, `watchdog.py`.
- Закреп №2 живой монитор «СТАТУС КОСМОДРОМА»: обновляется каждые 60 секунд через `edit_message_text` без звука, показывая процессы `AutoHotkey64`, `tg_control`, `OpenCode`, статус `AutoBackup`, `Git`, сводку CPU/RAM.

## Начало работы

```bash
# Запуск в автозагрузке (тихо)
C:\Users\user\AppData\Local\Programs\Python\Python315\pythonw.exe C:\Users\user\Downloads\temaproject\projects\tg_control\src\main.py
# Или через schtasks (время 30 мин):
schtasks /Create /tn "AutoBackup" /tr "C:\Users\user\AppData\Local\Programs\Python\Python315\pythonw.exe C:\Users\user\Downloads\temaproject\core\auto_backup.py"
```

## Ссылка на этот скилл

`/.opencode/skills/tg-bot-architecture/SKILL.md`

---
