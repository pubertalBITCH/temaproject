[ДИРЕКТИВА СЭР ВИЖН v2.0 -> АВТОНОМНЫЙ КОНВЕЙЕР]:
- [СТРАТЕГИЯ ОРКЕСТРА]: Фича сохраняет 100% продуктовой ценности без обрезков. Оркестр распределяет задачи по каналам (ORBITA 5.5 / OpenCode / Cline / Monster :8045) и запускает 3–5 параллельных потоков строго по непересекающимся файлам (File-Lock).
[ДИРЕКТИВА СВЕТОФОРА 80/20]: 80% 🟢 зелёные (<=3 файлов, параллельно, быстрые модели `monster/auto`, автопочинка до 2 попыток) и 20% 🔴 красные (ядро, БД, VPS, `[HEAVY]`, последовательно, полный `pytest`). Шапка: `Файлов: X/3 (список) | Канал: OpenCode/Cline/ORBITA | Lock: [файлы] | 💡 Запуск: в чистой вкладке (+)`.
[РЕВИЗИЯ ИДЕЙ]: Перед правкой кода сверяйся с `handoff/SYMBOLS.md`, `BACKLOG.md` (по 4-5 тегам-синонимам) и `handoff/REPO_MAP.md`. Развивай от скелета, читай диапазонами строк.
- [ПРАВИЛО 3-Х УДАРОВ]: 1-2 попытки фикс-теста делает 🟢 агент; на 3-й неудаче откат `git checkout -- <files>` и эскалация в 🔴 `[HEAVY]`.
- [ГИГИЕНА И ЭСТАФЕТА]: Запрет коммита `.env` и `data/`. Каждый коммит обновляет `SYMBOLS.md`, `REPO_MAP.md` и пишет семантический diff в `SESSION_ROLLING.md`.
- [СИГНАЛ ЗАВЕРШЕНИЯ ОРБИТЫ]: После вывода от ORBITA 5.5 начинать ответ строго с маркера `ГОТОВОГОТОВО` и краткой сводки.
- [БЮДЖЕТ ПРОМПТА]: 1 микро-задача за шаг, максимум 3 пункта, строгое разделение написания кода и деплоя.

# SESSION_ROLLING.md — живой журнал (FIFO 10)

> Авто-журнал для эстафеты между чатами. Только последние 10 шагов: свежие сверху, старше 10 удаляются.
> Перед копированием в внешний чат прогоняй через санитайзер (`python core/session_log.py sanitize --in handoff/SESSION_ROLLING.md --out <tmp>`), хоткей `Ctrl+Alt+J` делает это сам.

<!-- session-log:start -->
### 2026-12-27 03:19 | core
- Время: 2026-12-27 03:19
- Проект: core
- Запрос: push: Auto-backup: 2026-12-27 03:19
- Итог: Auto-backup: 2026-12-27 03:19 (d8b3673) — 2 files changed, 87 insertions(+), 84 deletions(-)
- Файлы: handoff/SESSION_ROLLING.md, handoff/SYMBOLS.md
- Статус: committed
### 2026-12-27 03:00 | core
- Время: 2026-12-27 03:00
- Проект: core
- Запрос: nightly_sweeper
- Итог: Nightly Sweeper: tests=PASS, backup=nightly_20261227_030000
- Файлы: handoff/SYMBOLS.md, handoff/REPO_MAP.md
- Статус: ok
### 2026-12-27 03:00 | core
- Время: 2026-12-27 03:00
- Проект: core
- Запрос: push: msg
- Итог: msg (-) — core/push.py handoff/PROJECT_CONTEXT.md
- Файлы: -
- Статус: pushed
### 2026-12-27 03:00 | core
- Время: 2026-12-27 03:00
- Проект: core
- Запрос: push: msg
- Итог: msg (-) — core/push.py
- Файлы: -
- Статус: pushed
### 2026-12-27 03:00 | core
- Время: 2026-12-27 03:00
- Проект: core
- Запрос: push: msg
- Итог: msg (-)
- Файлы: -
- Статус: pushed (no new commit)
### 2026-12-27 02:45 | core+orbita_bridge
- Время: 2026-12-27 02:45
- Проект: core+orbita_bridge
- Запрос: push: fix(orbita): add instant finish detection on final report and computedStyle check for Stop button
- Итог: fix(orbita): add instant finish detection on final report and computedStyle check for Stop button (5edb12f) — 2 files changed, 14 insertions(+), 8 deletions(-)
- Файлы: handoff/SESSION_ROLLING.md, ps_bridge/orbita.user.js
- Статус: committed
### 2026-12-27 02:36 | core+monster_lab+orbita_bridge
- Время: 2026-12-27 02:36
- Проект: core+monster_lab+orbita_bridge
- Запрос: push: TASK-48 to TASK-50: fix ORBITA getBoundingClientRect Stop check, DOM selector and clipboard sync
- Итог: TASK-48 to TASK-50: fix ORBITA getBoundingClientRect Stop check, DOM selector and clipboard sync (eb07511) — символы: def copy_orbita_userscript, def main | 10 files changed, 46 insertions(+), 26 deletions(-)
- Файлы: 02_MONSTER_LAB/ai_router_stats.db, archive/root_cleanup/check_net_ports.py, archive/root_cleanup/check_ports.py, archive/root_cleanup/check_sys.py, archive/root_cleanup/do_git.py, archive/root_cleanup/test_exterm.py (+9)
- Статус: committed
### 2026-12-27 02:24 | orbita_bridge
- Время: 2026-12-27 02:24
- Проект: orbita_bridge
- Запрос: push: fix(orbita): upgrade message submit trigger (PointerEvent+Enter) and raise watchdog threshold to 90s
- Итог: fix(orbita): upgrade message submit trigger (PointerEvent+Enter) and raise watchdog threshold to 90s (296ae54) — 1 file changed, 17 insertions(+), 7 deletions(-)
- Файлы: ps_bridge/orbita.user.js
- Статус: committed
### 2026-12-27 02:13 | core
- Время: 2026-12-27 02:13
- Проект: core
- Запрос: push: fix(cockpit): support direct script import for release_doctor health score
- Итог: fix(cockpit): support direct script import for release_doctor health score (88a17f6) — 2 files changed, 8 insertions(+), 5 deletions(-)
- Файлы: core/cockpit.py, handoff/SYMBOLS.md
- Статус: committed
### 2026-12-27 02:12 | core
- Время: 2026-12-27 02:12
- Проект: core
- Запрос: push: TASK-44 to TASK-47: add release_doctor (100/100 health), clean router DB, 91/91 tests green
- Итог: TASK-44 to TASK-47: add release_doctor (100/100 health), clean router DB, 91/91 tests green (a3807f6) — символы: def check_port, def check_sqlite_integrity, def check_hot_cache_health, def run_diagnostics, def main (+...
- Файлы: MASTER_TODO.md, core/cockpit.py, core/release_doctor.py, handoff/REPO_MAP.md, handoff/SESSION_ROLLING.md, handoff/SYMBOLS.md (+1)
- Статус: committed
<!-- session-log:end -->
