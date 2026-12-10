# templates/server — опциональный серверный комплект

Обезличенные шаблоны для VPS: сторож сервисов и схемы прокси-связок.
Здесь **нет реальных IP, токенов и ID** — только плейсхолдеры вида
`<VPS_IP>`, `<PROXY_IP>`, `<BOT_TOKEN>`, `<ADMIN_ID>`. Подставьте свои
значения в `.env` на сервере и не коммитьте этот файл.

## Состав

| Файл | Назначение |
| --- | --- |
| `watchdog.sh` | Проверяет Docker-контейнер или TCP-порт, перезапускает сервис, шлёт алерт в Telegram. |
| `vless-socat.service` | systemd-юнит прокси-связки `socat` (порт VPS → прокси-узел). |
| `socat-optimized.sh` | Ручной запуск оптимизированного `socat` с контролем форкинга. |
| `setup-iptables-dnat.sh` | Прозрачный проброс через `iptables DNAT` (максимальная скорость). |
| `.env.example` | Образец конфигурации со всеми плейсхолдерами. |

## Быстрый старт

1. Скопируйте комплект на сервер:

   ```bash
   scp -r templates/server root@<VPS_IP>:/opt/<project>/server
   ```

2. Создайте конфигурацию и заполните плейсхолдеры:

   ```bash
   cd /opt/<project>/server
   cp .env.example .env
   chmod 600 .env
   nano .env
   ```

3. Проверьте сторожа вручную:

   ```bash
   ENV_FILE=/opt/<project>/server/.env bash watchdog.sh
   ```

4. Поставьте сторожа в cron (каждые 2 минуты):

   ```cron
   */2 * * * * ENV_FILE=/opt/<project>/server/.env /opt/<project>/server/watchdog.sh >> /var/log/watchdog.log 2>&1
   ```

### Вариант со systemd

```ini
# /etc/systemd/system/watchdog.service
[Unit]
Description=Server watchdog

[Service]
Type=oneshot
Environment=ENV_FILE=/opt/<project>/server/.env
ExecStart=/opt/<project>/server/watchdog.sh
```

```ini
# /etc/systemd/system/watchdog.timer
[Unit]
Description=Run server watchdog every 2 minutes

[Timer]
OnBootSec=2min
OnUnitActiveSec=2min

[Install]
WantedBy=timers.target
```

```bash
systemctl daemon-reload
systemctl enable --now watchdog.timer
```

## Прокси-связки

Два взаимозаменяемых подхода:

- **socat** (`vless-socat.service` или `socat-optimized.sh`) — простой
  userspace-мост, легко отлаживать.
- **iptables DNAT** (`setup-iptables-dnat.sh`) — прозрачный проброс на уровне
  ядра, меньше накладных расходов, но правила зависят от интерфейса.

Порядок установки юнита:

```bash
cp vless-socat.service /etc/systemd/system/
# отредактируйте плейсхолдеры в файле
systemctl daemon-reload
systemctl enable --now vless-socat
systemctl status vless-socat
```

> ⚠️ `setup-iptables-dnat.sh` очищает таблицы `nat` и `mangle`. Перед запуском
> сохраните текущие правила: `iptables-save > /root/iptables.bak`.

## Безопасность

- В репозитории только шаблоны: реальные адреса и секреты хранятся в `.env`
  на сервере (права `600`, файл в `.gitignore`).
- Алерты Telegram работают, только если в `.env` заданы `BOT_TOKEN` и `ADMIN_ID`;
  иначе `watchdog.sh` просто пишет в лог.
- Тест-охранник `tests/test_server_templates.py` не даст закоммитить реальный
  IPv4-адрес или похожий на токен секрет в эту папку.
