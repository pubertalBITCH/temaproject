# SESSION_ROLLING.md — живой журнал (FIFO 10)

> Авто-журнал для эстафеты между чатами. Только последние 10 шагов: свежие сверху, старше 10 удаляются.
> Перед копированием в внешний чат прогоняй через санитайзер (`python core/session_log.py sanitize --in handoff/SESSION_ROLLING.md --out <tmp>`), хоткей `Ctrl+Alt+J` делает это сам.

<!-- session-log:start -->
### 2026-12-09 16:25 | core
- Время: 2026-12-09 16:25
- Проект: core
- Запрос: Исправлены опечатки в README.md, добавлен deploy.py и --deploy в push.py, убраны привязки к Windows (горячие клавиши), серверные скрипты перемещены в archive/server_infra/
- Итог: Успешно обновлен README.md, структура корня очищена, изменения запущены через push.py
- Файлы: README.md, archive/server_infra/*
- Статус: success
### 2026-12-09 16:25 | core
- Время: 2026-12-09 16:25
- Проект: core
- Запрос: push: docs: fix README typos, document deploy.py and clean server scripts from root
- Итог: docs: fix README typos, document deploy.py and clean server scripts from root (ebe2948)
- Файлы: README.md, SOCAT_OPTIMIZATION_SUMMARY.md, archive/server_infra/SOCAT_OPTIMIZATION_SUMMARY.md, archive/server_infra/network-optimization.sh, archive/server_infra/setup-iptables-dnat.sh, archive/server_infra/setup-socat-iptables.sh (+10)
- Статус: pushed
### 2026-12-09 16:25 | core
- Время: 2026-12-09 16:25
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed (no new commit)
### 2026-12-09 16:23 | core
- Время: 2026-12-09 16:23
- Проект: core
- Запрос: push: --help
- Итог: --help (077fa51)
- Файлы: handoff/SESSION_ROLLING.md
- Статус: pushed
### 2026-12-09 16:22 | core
- Время: 2026-12-09 16:22
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed (no new commit)
### 2026-12-09 16:18 | core
- Время: 2026-12-09 16:18
- Проект: core
- Запрос: Проведи полную построчную ревизию корневого README.md
- Итог: Убраны маркетинговые преувеличения, привязка к конкретным агентам, оставлены реальные скрипты core/ и актуальные механики (горячий кэш, AST-индекс SYMBOLS.md, REPO_MAP.md), выполнен push через core/push.py
- Файлы: README.md
- Статус: success
### 2026-12-09 16:18 | core
- Время: 2026-12-09 16:18
- Проект: core
- Запрос: push: docs: align README strictly with actual codebase
- Итог: docs: align README strictly with actual codebase (3dbd1cd)
- Файлы: README.md, handoff/SESSION_ROLLING.md
- Статус: pushed
### 2026-12-09 16:17 | core
- Время: 2026-12-09 16:17
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed (no new commit)
### 2026-12-09 16:11 | core
- Время: 2026-12-09 16:11
- Проект: core
- Запрос: Проведи финальное ТО витрины README.md перед публичным релизом
- Итог: Обновлен заголовок README, ссылки на модули оформлены как приватные репо, провайдеры ИИ приведены к виду Google Gemini / Groq / OpenAI-совместимые, выполнен push
- Файлы: README.md
- Статус: success
### 2026-12-09 16:11 | core
- Время: 2026-12-09 16:11
- Проект: core
- Запрос: push: docs: polish public README showcase for v1.0.0
- Итог: docs: polish public README showcase for v1.0.0 (5e8f083)
- Файлы: README.md, handoff/SESSION_ROLLING.md
- Статус: pushed
<!-- session-log:end -->
