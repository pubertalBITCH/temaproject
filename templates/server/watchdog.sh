#!/usr/bin/env bash
# =============================================================================
# watchdog.sh — универсальный сторож сервера (VPS)
# -----------------------------------------------------------------------------
# Проверяет Docker-контейнер или TCP-порт и автоматически перезапускает
# сервис при падении. Алерты отправляются в Telegram.
#
# Все значения вынесены в .env (см. .env.example рядом) либо в переменные
# окружения. В шаблоне НЕТ реальных IP, токенов и ID — только плейсхолдеры.
#
# Запуск вручную:   bash templates/server/watchdog.sh
# Запуск из cron:   */2 * * * * /opt/<project>/watchdog.sh >> /var/log/watchdog.log 2>&1
# Запуск из systemd: см. README.md рядом.
# =============================================================================
set -uo pipefail

ENV_FILE="${ENV_FILE:-/opt/<project>/.env}"

# shellcheck disable=SC1090
if [ -f "$ENV_FILE" ]; then
    set -a
    . "$ENV_FILE"
    set +a
fi

# --- Режим проверки: container | port ---------------------------------------
WATCH_MODE="${WATCH_MODE:-container}"
# container — следим за Docker-контейнером; port — за прослушиванием порта.

CONTAINER_NAME="${CONTAINER_NAME:-<CONTAINER_NAME>}"
CHECK_HOST="${CHECK_HOST:-127.0.0.1}"
CHECK_PORT="${CHECK_PORT:-<CHECK_PORT>}"
RESTART_CMD="${RESTART_CMD:-docker restart <CONTAINER_NAME>}"

# Telegram-алерты (необязательно: если не заданы — только лог).
BOT_TOKEN="${BOT_TOKEN:-<BOT_TOKEN>}"
ADMIN_ID="${ADMIN_ID:-<ADMIN_ID>}"

LOG_PREFIX="[watchdog $(date '+%Y-%m-%d %H:%M:%S')]"

log() { echo "$LOG_PREFIX $*"; }

notify() {
    local text="$1"
    if [ -z "$BOT_TOKEN" ] || [ -z "$ADMIN_ID" ]; then
        return 0
    fi
    case "$BOT_TOKEN" in
        "<BOT_TOKEN>"|"") return 0 ;;
    esac
    case "$ADMIN_ID" in
        "<ADMIN_ID>"|"") return 0 ;;
    esac
    curl -fsS --max-time 10 \
        "https://api.telegram.org/bot${BOT_TOKEN}/sendMessage" \
        -d "chat_id=${ADMIN_ID}" \
        --data-urlencode "text=${text}" >/dev/null 2>&1 || true
}

is_container_up() {
    docker inspect -f '{{.State.Running}}' "$CONTAINER_NAME" 2>/dev/null | grep -q '^true$'
}

is_port_open() {
    if command -v nc >/dev/null 2>&1; then
        nc -z -w 3 "$CHECK_HOST" "$CHECK_PORT" >/dev/null 2>&1
    else
        (echo >"/dev/tcp/${CHECK_HOST}/${CHECK_PORT}") >/dev/null 2>&1
    fi
}

restart_service() {
    log "перезапуск: $RESTART_CMD"
    if sh -c "$RESTART_CMD" >/dev/null 2>&1; then
        sleep 5
        notify "🔄 Watchdog: сервис перезапущен на $(hostname)"$'\n'"Команда: $RESTART_CMD"
        log "перезапуск выполнен"
        return 0
    fi
    notify "🚨 Watchdog: НЕ удалось перезапустить сервис на $(hostname)"$'\n'"Команда: $RESTART_CMD"
    log "перезапуск не удался"
    return 1
}

main() {
    case "$WATCH_MODE" in
        container)
            if is_container_up; then
                log "контейнер ${CONTAINER_NAME}: OK"
                return 0
            fi
            log "контейнер ${CONTAINER_NAME}: DOWN"
            notify "🚨 Watchdog: контейнер ${CONTAINER_NAME} упал на $(hostname)"
            restart_service && exit 0 || exit 1
            ;;
        port)
            if is_port_open; then
                log "порт ${CHECK_HOST}:${CHECK_PORT}: OK"
                return 0
            fi
            log "порт ${CHECK_HOST}:${CHECK_PORT}: недоступен"
            notify "🚨 Watchdog: порт ${CHECK_HOST}:${CHECK_PORT} не отвечает на $(hostname)"
            restart_service && exit 0 || exit 1
            ;;
        *)
            log "неизвестный WATCH_MODE='${WATCH_MODE}' (ожидается container или port)"
            exit 2
            ;;
    esac
}

main "$@"
