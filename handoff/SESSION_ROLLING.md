[ДИРЕКТИВА ОРКЕСТР -> ПОДСИСТЕМА СВЕТОФОР 80/20]:
- [СТРАТЕГИЯ ОРКЕСТРА]: Фича сохраняет полную продуктовую ценность без кастрации. Оркестр распределяет работу по каналам (ORBITA 4.0 / OpenCode / Cline) и запускает 3-5 параллельных потоков только по непересекающимся файлам.
- [ТАКТИКА СВЕТОФОРА 80/20]: Внутри эпика Оркестр нарезает исполнение на чистые шаги: 80% 🟢 зелёные (<=3 файлов, параллельно, автопочинка тестов до 3 попыток) и 20% 🔴 красные (ядро/стыки/VPS, последовательно с полным прогоном тестов). В каждом промпте указывать: «Файлов: X/3 (список) | Канал: OpenCode/Cline/ORBITA | 💡 Запуск: в чистой вкладке (+)».
- [РЕВИЗИЯ ИДЕЙ]: Перед новой идеей проверь реестр фич, BACKLOG.md (с синонимами) и SYMBOLS.md — если скелет есть, развивай от него. Новые записи в BACKLOG.md сохраняй с 4-5 тегами-синонимами.
- [СИГНАЛ ЗАВЕРШЕНИЯ ОРБИТЫ]: После получения финального вывода от ORBITA 4.0 начинать ответ строго с маркера ГОТОВОГОТОВО и давать краткую сводку по результату.

# SESSION_ROLLING.md — живой журнал (FIFO 10)

> Авто-журнал для эстафеты между чатами. Только последние 10 шагов: свежие сверху, старше 10 удаляются.
> Перед копированием в внешний чат прогоняй через санитайзер (`python core/session_log.py sanitize --in handoff/SESSION_ROLLING.md --out <tmp>`), хоткей `Ctrl+Alt+J` делает это сам.

<!-- session-log:start -->
### 2026-12-26 23:39 | core
- Время: 2026-12-26 23:39
- Проект: core
- Запрос: push: Quick update
- Итог: Quick update (4655b20)
- Файлы: 02_MONSTER_LAB/ai_router_stats.db, 03_INQUISITOR/INCIDENTS_REPORT.md, 03_INQUISITOR/inquisitor_daemon.py, EasyAntiCheat/Certificates/base.bin, EasyAntiCheat/Certificates/base.cer, EasyAntiCheat/Certificates/runtime.conf (+67)
- Статус: pushed
### 2026-12-26 23:38 | core
- Время: 2026-12-26 23:38
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed
### 2026-12-26 23:38 | core
- Время: 2026-12-26 23:38
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed (no new commit)
### 2026-12-19 20:22 | core
- Время: 2026-12-19 20:22
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed
### 2026-12-19 20:22 | core
- Время: 2026-12-19 20:22
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed (no new commit)
### 2026-12-19 17:05 | KOSMODROM
- Время: 2026-12-19 17:05
- Проект: KOSMODROM
- Запрос: Спринт по Директиве Оркестр: /week, Vault Q&A, ephemeral cleanup и value funnel
- Итог: Коммит cd23c6e (11 файлов, 22 теста зелёные), запущен общий push
- Файлы: projects/private-project/src/bot.py,projects/private-project/src/handlers/notes_handler.py,projects/private-project/src/handlers/stats_handler.py,projects/private-project/src/services/billing.py
- Статус: ok
### 2026-12-19 17:05 | core
- Время: 2026-12-19 17:05
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed
### 2026-12-19 17:05 | core
- Время: 2026-12-19 17:05
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed (no new commit)
### 2026-12-19 15:40 | KOSMODROM
- Время: 2026-12-19 15:40
- Проект: KOSMODROM
- Запрос: Финальный чек-ап перед переездом в новый чат
- Итог: ORBITA 4.0 (автопилот + Drag&Drop), Monster Bridge AutoTuner, единая ДИРЕКТИВА ОРКЕСТР -> СВЕТОФОР 80/20 и 662 зелёных теста готовы
- Файлы: handoff/DIRECTIVE.md,core/sync_directives.py,core/session_log.py,projects/private-project/BACKLOG.md
- Статус: ok
### 2026-12-19 15:11 | KOSMODROM
- Время: 2026-12-19 15:11
- Проект: KOSMODROM
- Запрос: Вшит сигнал ГОТОВОГОТОВО в DIRECTIVE.md и закрыт техдолг тестов
- Итог: Синхронизированы все кэши, обновлен BACKLOG.md
- Файлы: handoff/DIRECTIVE.md,projects/private-project/BACKLOG.md
- Статус: ok
<!-- session-log:end -->
