#!/usr/bin/env bash
set -euo pipefail
umask 027

APP_DIR="${APP_DIR:-/opt/frankphoto}"
SERVICE_NAME="${SERVICE_NAME:-frankphoto.service}"
VENV_DIR="${VENV_DIR:-${APP_DIR}/.venv}"
BRANCH="${DEPLOY_BRANCH:-main}"
HTTP_PORT="${HTTP_PORT:-8000}"
LOCAL_BASE_URL="${LOCAL_BASE_URL:-http://127.0.0.1:${HTTP_PORT}}"
PUBLIC_HTTPS_URL="${PUBLIC_HTTPS_URL:-https://45-130-171-216.sslip.io}"
PUBLIC_HTTPS_URL="${PUBLIC_HTTPS_URL%/}"
BACKUP_DIR="${APP_DIR}/.deploy_backups"
LOG_FILE="${BACKUP_DIR}/deploy.log"
LOCK_FILE="/tmp/frankphoto-deploy.lock"
REQ_HASH_FILE="${BACKUP_DIR}/requirements.sha256"

log() {
  local ts
  ts="$(date -u '+%Y-%m-%dT%H:%M:%SZ')"
  printf '[%s] %s\n' "$ts" "$*"
}

append_deploy_log() {
  mkdir -p "$BACKUP_DIR"
  printf '%s\n' "$*" >> "$LOG_FILE"
}

sha256_file() {
  if [ -f "$1" ]; then
    sha256sum "$1" | awk '{print $1}'
  else
    echo "missing"
  fi
}

check_port_listening() {
  if command -v ss >/dev/null 2>&1; then
    ss -ltn "( sport = :${HTTP_PORT} )" 2>/dev/null | grep -q ":${HTTP_PORT}"
    return $?
  fi
  "${VENV_DIR}/bin/python" - <<PYEOF
import socket, sys
s = socket.socket()
s.settimeout(2)
try:
    s.connect(("127.0.0.1", int("${HTTP_PORT}")))
    sys.exit(0)
except OSError:
    sys.exit(1)
finally:
    s.close()
PYEOF
}

check_single_bot_instance() {
  local main_pid extra_pids
  main_pid="$(/bin/systemctl show -p MainPID --value "$SERVICE_NAME" 2>/dev/null || echo "0")"
  if [ -z "$main_pid" ] || [ "$main_pid" = "0" ]; then
    log "ERROR: Не удалось получить MainPID сервиса ${SERVICE_NAME}."
    return 1
  fi
  extra_pids="$(pgrep -f "(run_polling\.py|run_vps\.py|${APP_DIR}/\.venv/bin/python)" 2>/dev/null | grep -vx "$main_pid" || true)"
  if [ -n "$extra_pids" ]; then
    # Фильтруем дочерние процессы самого MainPID и текущий deploy-процесс
    local real_dups=""
    local pid ppid
    for pid in $extra_pids; do
      [ "$pid" = "$$" ] && continue
      ppid="$(ps -o ppid= -p "$pid" 2>/dev/null | tr -d ' ' || true)"
      if [ "$ppid" != "$main_pid" ] && [ "$ppid" != "$$" ]; then
        real_dups="${real_dups} ${pid}"
      fi
    done
    if [ -n "${real_dups// /}" ]; then
      log "ERROR: Обнаружены дублирующие процессы бота (PIDs:${real_dups}, MainPID=${main_pid})."
      return 1
    fi
  fi
  return 0
}

verify_health() {
  local since_iso="$1"
  local attempt
  local healthy=0

  for attempt in $(seq 1 20); do
    local substate
    substate="$(/bin/systemctl show -p SubState --value "$SERVICE_NAME" 2>/dev/null || echo "unknown")"
    if /bin/systemctl is-active --quiet "$SERVICE_NAME" && [ "$substate" = "running" ]; then
      if check_port_listening; then
        local health_resp
        health_resp="$(curl -fsS --max-time 5 "${LOCAL_BASE_URL}/health" 2>/dev/null || true)"
        if printf '%s' "$health_resp" | grep -q '"status"' && printf '%s' "$health_resp" | grep -q '"ok"'; then
          healthy=1
          break
        fi
      fi
    fi
    sleep 2
  done

  if [ "$healthy" -ne 1 ]; then
    log "ERROR: Сервис ${SERVICE_NAME}, порт ${HTTP_PORT} или ${LOCAL_BASE_URL}/health не прошли проверку."
    return 1
  fi
  log "OK: ${SERVICE_NAME} active (running), порт ${HTTP_PORT} слушает, локальный /health отвечает."

  # Проверка Mini App локально
  local local_app_code
  local_app_code="$(curl -fsS --max-time 8 -o /tmp/fp_local_app.html -w '%{http_code}' "${LOCAL_BASE_URL}/app" 2>/dev/null || echo "000")"
  if [ "$local_app_code" != "200" ] || ! grep -qi 'FrankPhoto' /tmp/fp_local_app.html; then
    rm -f /tmp/fp_local_app.html
    log "ERROR: Локальный Mini App ${LOCAL_BASE_URL}/app недоступен (HTTP ${local_app_code})."
    return 1
  fi
  rm -f /tmp/fp_local_app.html
  log "OK: Локальный Mini App (/app) отвечает HTTP 200."

  # Проверка единственного экземпляра бота
  if ! check_single_bot_instance; then
    return 1
  fi
  log "OK: Запущен единственный экземпляр бота."

  # Проверка логов Telegram polling/runtime на критические ошибки и конфликты
  sleep 2
  local recent_logs
  recent_logs="$(sudo -n /bin/journalctl -u "$SERVICE_NAME" --since "$since_iso" --no-pager 2>/dev/null || true)"
  if printf '%s' "$recent_logs" | grep -Eqi 'TelegramConflictError|Conflict: terminated by other getUpdates|ConfigError|Traceback \(most recent call last\)'; then
    log "ERROR: В логах ${SERVICE_NAME} обнаружены критические ошибки запуска или конфликт Telegram polling!"
    printf '%s\n' "$recent_logs" | tail -n 25
    return 1
  fi
  log "OK: Критических ошибок и конфликтов Telegram polling в journalctl не обнаружено."

  # Проверка HTTPS и внешнего Mini App (Caddy + sslip.io)
  if [ -n "$PUBLIC_HTTPS_URL" ]; then
    local https_health="" https_app_code="000" attempt
    # Public DNS/TLS may need a few seconds after restart; retry transient failures.
    for attempt in 1 2 3 4 5; do
      https_health="$(curl -fsS --connect-timeout 5 --max-time 15 "${PUBLIC_HTTPS_URL}/health" 2>/dev/null || true)"
      if printf '%s' "$https_health" | grep -q '"status"' && printf '%s' "$https_health" | grep -q '"ok"'; then
        break
      fi
      log "WARN: HTTPS /health попытка ${attempt}/5 не прошла; повтор через 3 секунды."
      sleep 3
    done
    if ! printf '%s' "$https_health" | grep -q '"status"' || ! printf '%s' "$https_health" | grep -q '"ok"'; then
      log "ERROR: HTTPS проверка ${PUBLIC_HTTPS_URL}/health не пройдена после 5 попыток."
      return 1
    fi

    local app_ok=0
    for attempt in 1 2 3 4 5; do
      https_app_code="$(curl -sS --connect-timeout 5 --max-time 15 -o /tmp/fp_https_app.html -w '%{http_code}' "${PUBLIC_HTTPS_URL}/app" 2>/dev/null || true)"
      if [ "$https_app_code" = "200" ] && grep -qi 'FrankPhoto' /tmp/fp_https_app.html 2>/dev/null; then
        app_ok=1
        break
      fi
      log "WARN: HTTPS /app попытка ${attempt}/5 не прошла (HTTP ${https_app_code}); повтор через 3 секунды."
      sleep 3
    done
    rm -f /tmp/fp_https_app.html
    if [ "$app_ok" -ne 1 ]; then
      log "ERROR: HTTPS Mini App ${PUBLIC_HTTPS_URL}/app недоступен после 5 попыток (HTTP ${https_app_code})."
      return 1
    fi
    log "OK: HTTPS (${PUBLIC_HTTPS_URL}/health и /app) работает."
  fi

  return 0
}

install_vps_entrypoint() {
  local source="${APP_DIR}/deploy/run_vps.py"
  local target="${APP_DIR}/run_vps.py"
  if [ ! -f "$source" ]; then
    log "ERROR: Не найден управляемый entrypoint $source"
    return 1
  fi
  "${VENV_DIR}/bin/python" -m py_compile "$source"
  install -m 0644 "$source" "${target}.new"
  mv -f "${target}.new" "$target"
  log "OK: VPS entrypoint обновлён из deploy/run_vps.py."
}

install_deps_if_needed() {
  local current_hash saved_hash
  current_hash="$(sha256_file "${APP_DIR}/requirements.txt")"
  saved_hash="$(cat "$REQ_HASH_FILE" 2>/dev/null || echo "")"
  if [ "$current_hash" != "$saved_hash" ] && [ -f "${APP_DIR}/requirements.txt" ]; then
    log "Обнаружено изменение requirements.txt — устанавливаю зависимости в ${VENV_DIR}..."
    "${VENV_DIR}/bin/pip" install --disable-pip-version-check --no-input -r "${APP_DIR}/requirements.txt"
    printf '%s' "$current_hash" > "$REQ_HASH_FILE"
    log "OK: Зависимости обновлены."
  else
    log "requirements.txt не изменился — установка зависимостей пропущена."
  fi
}

backup_state() {
  mkdir -p "$BACKUP_DIR"
  chmod 700 "$BACKUP_DIR"
  local ts
  ts="$(date -u '+%Y%m%d_%H%M%S')"

  if [ -f "${APP_DIR}/.env" ]; then
    cp -p "${APP_DIR}/.env" "${BACKUP_DIR}/env_${ts}.bak"
    chmod 600 "${BACKUP_DIR}/env_${ts}.bak"
    ls -1t "${BACKUP_DIR}"/env_*.bak 2>/dev/null | tail -n +11 | xargs -r rm -f --
  fi

  # Если в проекте есть локальные SQLite-файлы, создаём их резервную копию (без удаления оригиналов)
  local db_file
  shopt -s nullglob
  for db_file in "${APP_DIR}"/*.db "${APP_DIR}"/*.sqlite "${APP_DIR}"/*.sqlite3; do
    cp -p "$db_file" "${BACKUP_DIR}/$(basename "$db_file").${ts}.bak"
    chmod 600 "${BACKUP_DIR}/$(basename "$db_file").${ts}.bak"
  done
  shopt -u nullglob
}

rollback_to_commit() {
  local prev_commit="$1"
  local reason="$2"
  log "ROLLBACK: Откатываю код к предыдущему коммиту ${prev_commit} (причина: ${reason})..."
  git -C "$APP_DIR" reset --hard "$prev_commit"
  install_vps_entrypoint || log "WARNING: Не удалось восстановить управляемый VPS entrypoint."
  install_deps_if_needed
  local rb_since
  rb_since="$(date -u '+%Y-%m-%d %H:%M:%S UTC')"
  sudo -n /bin/systemctl restart "$SERVICE_NAME"
  if verify_health "$rb_since"; then
    log "ROLLBACK OK: Предыдущая рабочая версия ${prev_commit} восстановлена и прошла проверки."
    append_deploy_log "$(date -u '+%Y-%m-%dT%H:%M:%SZ') | status=rolled_back | failed_commit=${DEPLOY_COMMIT:-unknown} | restored=${prev_commit} | actor=${DEPLOY_ACTOR:-manual} | run_id=${DEPLOY_RUN_ID:-local} | reason=${reason}"
  else
    log "CRITICAL: Сервис не прошёл проверку даже после отката на ${prev_commit}!"
    append_deploy_log "$(date -u '+%Y-%m-%dT%H:%M:%SZ') | status=rollback_failed | failed_commit=${DEPLOY_COMMIT:-unknown} | restored=${prev_commit} | actor=${DEPLOY_ACTOR:-manual} | run_id=${DEPLOY_RUN_ID:-local} | reason=${reason}"
  fi
}

main() {
  exec 9>"$LOCK_FILE"
  if ! flock -w 120 9; then
    log "ERROR: Другой деплой уже выполняется (lock ${LOCK_FILE})."
    exit 1
  fi

  if [ ! -d "$APP_DIR/.git" ]; then
    log "ERROR: ${APP_DIR} не является Git-репозиторием. Сначала выполните deploy/setup_vds_cicd.sh."
    exit 1
  fi
  if [ ! -x "${VENV_DIR}/bin/python" ]; then
    log "ERROR: Не найден Python venv ${VENV_DIR}."
    exit 1
  fi

  cd "$APP_DIR"

  local prev_commit
  prev_commit="$(git rev-parse HEAD)"
  backup_state
  printf '%s\n' "$prev_commit" > "${BACKUP_DIR}/prev_commit"

  # Не позволяем перезаписать .env даже если кто-то случайно добавил его
  if [ ! -f "${APP_DIR}/.env" ]; then
    log "WARNING: Файл ${APP_DIR}/.env отсутствует (продолжаю без изменения переменных окружения)."
  fi

  log "Текущий коммит: ${prev_commit}. Получаю обновления из origin/${BRANCH}..."
  git fetch --prune origin "$BRANCH"

  local target_ref="origin/${BRANCH}"
  if [ -n "${DEPLOY_COMMIT:-}" ] && git cat-file -e "${DEPLOY_COMMIT}^{commit}" 2>/dev/null; then
    target_ref="${DEPLOY_COMMIT}"
  fi
  local target_commit
  target_commit="$(git rev-parse "$target_ref")"

  if [ "$target_commit" = "$prev_commit" ]; then
    log "Код уже на целевом коммите ${target_commit}. Выполняю проверку зависимостей и перезапуск сервиса..."
  else
    log "Обновляю рабочую копию: ${prev_commit} -> ${target_commit} (ветка ${BRANCH})..."
    git checkout -B "$BRANCH" >/dev/null 2>&1
    git reset --hard "$target_commit"
  fi

  # Делаем скрипты деплоя исполняемыми
  chmod +x "${APP_DIR}"/deploy/*.sh 2>/dev/null || true

  if ! install_vps_entrypoint; then
    rollback_to_commit "$prev_commit" "vps_entrypoint_install_failed"
    exit 1
  fi

  if ! install_deps_if_needed; then
    rollback_to_commit "$prev_commit" "pip_install_failed"
    exit 1
  fi

  if ! "${VENV_DIR}/bin/python" -m compileall -q api bot run_polling.py; then
    rollback_to_commit "$prev_commit" "python_compile_failed"
    exit 1
  fi

  local deploy_since
  deploy_since="$(date -u '+%Y-%m-%d %H:%M:%S UTC')"
  log "Перезапускаю ${SERVICE_NAME}..."
  if ! sudo -n /bin/systemctl restart "$SERVICE_NAME"; then
    rollback_to_commit "$prev_commit" "systemctl_restart_failed"
    exit 1
  fi

  if ! verify_health "$deploy_since"; then
    rollback_to_commit "$prev_commit" "health_check_failed"
    exit 1
  fi

  printf '%s\n' "$target_commit" > "${BACKUP_DIR}/last_good_commit"
  append_deploy_log "$(date -u '+%Y-%m-%dT%H:%M:%SZ') | status=success | prev=${prev_commit} | commit=${target_commit} | branch=${BRANCH} | actor=${DEPLOY_ACTOR:-manual} | run_id=${DEPLOY_RUN_ID:-local}"
  log "DEPLOY SUCCESS: FrankPhoto обновлён до ${target_commit} и прошёл все 7 проверок."
}

main "$@"
