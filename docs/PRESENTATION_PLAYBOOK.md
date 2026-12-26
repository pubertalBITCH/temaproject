# PRESENTATION PLAYBOOK

## 3‑minute live demo script for the Bot

### 1. Opening – "Pulse of the Day"
- **Greeting**: "Привет, команда! Погружаемся в «Пульс дня» – краткую статистику за последние 24 часа."
- **Metrics shown**:
  - **Эфемерные статусы** – количество новых коротких статус‑сообщений, опубликованных сегодня.
  - **Счётчик сэкономленного времени** – агрегированное время, которое сэкономили коллеги, используя автоматизацию, отображается в `/stats`.
  - **Ключевой KPI** – % завершённых задач в срок.
- **Visual**: вывод в виде карточки сообщения в чат‑боте (markdown + emoji).

### 2. Deep‑dive – Clean Ephemeral Statuses
- Explain that *эфемерные* статусы исчезают автоматически через 24 ч, помогая держать канал чистым.
- Show example command:
  ```
  /status set "🚀 Работал над API" –expires 24h
  ```
- Demonstrate how the bot aggregates them and presents a concise list.

### 3. Time‑Savings Counter (`/stats`)
- Run `/stats` command.
- Bot replies with something like:
  ```
  📈 Сэкономленное время: **12 ч 45 м**
  🔧 Автоматизировано: 27 задач
  🎯 Текущий прогресс: 94 % от плана
  ```
- Highlight the monetary value (e.g., *≈ $1 200* saved based on avg $100/h).

### 4. Value Numbers
| Metric | Today | Week | Month |
|--------|-------|------|-------|
| Эфемерные статусы | 8 | 54 | 210 |
| Сэкономленное время | 3 ч 20 м | 21 ч 10 м | 92 ч 45 м |
| Экономия (USD) | $320 | $2 100 | $9 200 |

### 5. Roadmap – Ideas for Growth
- **Voice audio briefing** – bot генерирует короткий аудио‑обзор дня и отправляет в чат.
- **Smart overdue‑task ping** – AI‑модуль анализирует дедлайны и отправляет персонализированные напоминания.
- **Team delegation assistant** – автоматическое распределение задач по доступности участников.
- **Weekly PDF report** – формируется красивый PDF‑отчёт со всеми KPI и отправляется в канал.

### 6. Closing
- "Это лишь начало. Мы уже экономим время и деньги, а дальше — голосовые брифинги, умные напоминания и автоматизированные отчёты. Готовы вывести продуктивность на новый уровень?"
- Call‑to‑action: предложить подключить бота к другим проектам.

---
*Prepared for internal presentation of the private_project bot.*
