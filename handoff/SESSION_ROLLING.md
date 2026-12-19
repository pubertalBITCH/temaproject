[ДИРЕКТИВА ОРКЕСТР -> ПОДСИСТЕМА СВЕТОФОР 80/20]:
- [СТРАТЕГИЯ ОРКЕСТРА]: Фича сохраняет полную продуктовую ценность без кастрации. Оркестр распределяет работу по каналам (ORBITA 4.0 / OpenCode / Cline) и запускает 3-5 параллельных потоков только по непересекающимся файлам.
- [ТАКТИКА СВЕТОФОРА 80/20]: Внутри эпика Оркестр нарезает исполнение на чистые шаги: 80% 🟢 зелёные (<=3 файлов, параллельно, автопочинка тестов до 3 попыток) и 20% 🔴 красные (ядро/стыки/VPS, последовательно с полным прогоном тестов). В каждом промпте указывать: «Файлов: X/3 (список) | Канал: OpenCode/Cline/ORBITA | 💡 Запуск: в чистой вкладке (+)».
- [РЕВИЗИЯ ИДЕЙ]: Перед новой идеей проверь реестр фич, BACKLOG.md (с синонимами) и SYMBOLS.md — если скелет есть, развивай от него. Новые записи в BACKLOG.md сохраняй с 4-5 тегами-синонимами.
- [СИГНАЛ ЗАВЕРШЕНИЯ ОРБИТЫ]: После получения финального вывода от ORBITA 4.0 начинать ответ строго с маркера ГОТОВОГОТОВО и давать краткую сводку по результату.

# SESSION_ROLLING.md — живой журнал (FIFO 10)

> Авто-журнал для эстафеты между чатами. Только последние 10 шагов: свежие сверху, старше 10 удаляются.
> Перед копированием в внешний чат прогоняй через санитайзер (`python core/session_log.py sanitize --in handoff/SESSION_ROLLING.md --out <tmp>`), хоткей `Ctrl+Alt+J` делает это сам.

<!-- session-log:start -->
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
### 2026-12-19 14:54 | KOSMODROM
- Время: 2026-12-19 14:54
- Проект: KOSMODROM
- Запрос: Синхронизация ДИРЕКТИВЫ ОРКЕСТР -> СВЕТОФОР 80/20
- Итог: Обновлены AGENTS.md, handoff/PROJECT_CONTEXT.md, PROJECT_CONTEXT.md и шаблон new_project.py
- Файлы: AGENTS.md,handoff/PROJECT_CONTEXT.md,projects/private-project/PROJECT_CONTEXT.md,core/new_project.py
- Статус: ok
### 2026-12-19 14:51 | KOSMODROM
- Время: 2026-12-19 14:51
- Проект: KOSMODROM
- Запрос: Синхронизация ДИРЕКТИВЫ ОРКЕСТР -> СВЕТОФОР 80/20
- Итог: Обновлены AGENTS.md, PROJECT_CONTEXT.md и PROJECT_CONTEXT.md
- Файлы: AGENTS.md,handoff/PROJECT_CONTEXT.md,projects/private-project/PROJECT_CONTEXT.md
- Статус: ok
### 2026-12-15 15:49 | core
- Время: 2026-12-15 15:49
- Проект: core
- Запрос: push: Quick update
- Итог: Quick update (d8af787)
- Файлы: handoff/SESSION_ROLLING.md
- Статус: pushed
### 2026-12-15 14:48 | core
- Время: 2026-12-15 14:48
- Проект: core
- Запрос: push: Quick update
- Итог: Quick update (2c708c2)
- Файлы: handoff/SESSION_ROLLING.md
- Статус: pushed
### 2026-12-15 14:47 | core
- Время: 2026-12-15 14:47
- Проект: core
- Запрос: push: Quick update
- Итог: Quick update (dbc0421)
- Файлы: handoff/SESSION_ROLLING.md
- Статус: pushed
### 2026-12-15 14:41 | core
- Время: 2026-12-15 14:41
- Проект: core
- Запрос: push: Quick update
- Итог: Quick update (7e92198)
- Файлы: handoff/SESSION_ROLLING.md
- Статус: pushed
### 2026-12-15 14:37 | core
- Время: 2026-12-15 14:37
- Проект: core
- Запрос: push: Quick update
- Итог: Quick update (f1bd2cf)
- Файлы: handoff/SESSION_ROLLING.md
- Статус: pushed
### 2026-12-15 14:11 | core
- Время: 2026-12-15 14:11
- Проект: core
- Запрос: push: Quick update
- Итог: Quick update (e2b00ba)
- Файлы: archive/root_cleanup/test_out.txt, archive/root_cleanup/test_output.txt, core/screenshot.ahk, handoff/SESSION_ROLLING.md, opencode.json
- Статус: pushed
<!-- session-log:end -->
