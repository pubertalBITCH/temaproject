[ДИРЕКТИВА ОРКЕСТР -> ПОДСИСТЕМА СВЕТОФОР 80/20]:
- [СТРАТЕГИЯ ОРКЕСТРА]: Фича сохраняет полную продуктовую ценность без кастрации. Оркестр распределяет работу по каналам (ORBITA 4.0 / OpenCode / Cline) и запускает 3-5 параллельных потоков только по непересекающимся файлам.
- [ТАКТИКА СВЕТОФОРА 80/20]: Внутри эпика Оркестр нарезает исполнение на чистые шаги: 80% 🟢 зелёные (<=3 файлов, параллельно, автопочинка тестов до 3 попыток) и 20% 🔴 красные (ядро/стыки/VPS, последовательно с полным прогоном тестов). В каждом промпте указывать: «Файлов: X/3 (список) | Канал: OpenCode/Cline/ORBITA | 💡 Запуск: в чистой вкладке (+)».
- [РЕВИЗИЯ ИДЕЙ]: Перед новой идеей проверь реестр фич, BACKLOG.md (с синонимами) и SYMBOLS.md — если скелет есть, развивай от него. Новые записи в BACKLOG.md сохраняй с 4-5 тегами-синонимами.
- [СИГНАЛ ЗАВЕРШЕНИЯ ОРБИТЫ]: После получения финального вывода от ORBITA 4.0 начинать ответ строго с маркера ГОТОВОГОТОВО и давать краткую сводку по результату.

# SESSION_ROLLING.md — живой журнал (FIFO 10)

> Авто-журнал для эстафеты между чатами. Только последние 10 шагов: свежие сверху, старше 10 удаляются.
> Перед копированием в внешний чат прогоняй через санитайзер (`python core/session_log.py sanitize --in handoff/SESSION_ROLLING.md --out <tmp>`), хоткей `Ctrl+Alt+J` делает это сам.

<!-- session-log:start -->
### 2026-12-31 18:06 | core
- Время: 2026-12-31 18:06
- Проект: core
- Запрос: push: msg
- Итог: msg (-) — core/push.py handoff/PROJECT_CONTEXT.md
- Файлы: -
- Статус: pushed
### 2026-12-31 18:06 | core
- Время: 2026-12-31 18:06
- Проект: core
- Запрос: push: msg
- Итог: msg (-) — core/push.py
- Файлы: -
- Статус: pushed
### 2026-12-31 18:06 | core
- Время: 2026-12-31 18:06
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed (no new commit)
### 2026-12-31 03:30 | KOSMODROM
- Время: 2026-12-31 03:30
- Проект: KOSMODROM
- Запрос: Ревизия идеи «Неубиваемый ЦУП (ps_bridge v2)» и фиксация 2026 года
- Итог: Проведена ревизия скелета ps_bridge/, добавлен Этап 18 в BACKLOG.md, обновлен SESSION_ROLLING.md и выполнен push через core/push.py.
- Файлы: BACKLOG.md, handoff/SESSION_ROLLING.md
- Статус: pushed
### 2026-12-31 03:00 | core
- Время: 2026-12-31 03:00
- Проект: core
- Запрос: nightly_sweeper
- Итог: Nightly Sweeper: tests=FAIL, backup=nightly_20261231_030001
- Файлы: handoff/SYMBOLS.md, handoff/REPO_MAP.md
- Статус: warn
### 2026-12-31 03:00 | core
- Время: 2026-12-31 03:00
- Проект: core
- Запрос: push: msg
- Итог: msg (-) — core/push.py handoff/PROJECT_CONTEXT.md
- Файлы: -
- Статус: pushed
### 2026-12-31 03:00 | core
- Время: 2026-12-31 03:00
- Проект: core
- Запрос: push: msg
- Итог: msg (-) — core/push.py
- Файлы: -
- Статус: pushed
### 2026-12-31 03:00 | core
- Время: 2026-12-31 03:00
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed (no new commit)
### 2026-12-31 02:59 | KOSMODROM
- Время: 2026-12-31 02:59
- Проект: KOSMODROM
- Запрос: Laptop setup restore
- Итог: Successfully restored missing hot caches and live journal on Tema12
- Файлы: -
- Статус: OK
### 2026-12-30 22:57 | core+inquisitor+monster_lab+orbita_br...
- Время: 2026-12-30 22:57
- Проект: core+inquisitor+monster_lab+orbita_br...
- Запрос: push: chore(sync): add node role guard to silent launchers and migration package
- Итог: chore(sync): add node role guard to silent launchers and migration package (0de87b6) — 5 files changed, 275 insertions(+), 3 deletions(-)
- Файлы: .gitignore, 02_MONSTER_LAB/start_monster_silent.vbs, 03_INQUISITOR/start_inquisitor_silent.vbs, ps_bridge/kosmodrom_start.vbs, ps_bridge/start_orbita_silent.vbs
- Статус: committed
<!-- session-log:end -->
