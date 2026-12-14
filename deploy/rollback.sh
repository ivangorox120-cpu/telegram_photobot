#!/usr/bin/env bash
set -euo pipefail
umask 027

APP_DIR="${APP_DIR:-/opt/frankphoto}"
SERVICE_NAME="${SERVICE_NAME:-frankphoto.service}"
VENV_DIR="${VENV_DIR:-${APP_DIR}/.venv}"
HTTP_PORT="${HTTP_PORT:-8000}"
LOCAL_BASE_URL="${LOCAL_BASE_URL:-http://127.0.0.1:${HTTP_PORT}}"
PUBLIC_HTTPS_URL="${PUBLIC_HTTPS_URL:-https://45.130.171.216.sslip.io}"
PUBLIC_HTTPS_URL="${PUBLIC_HTTPS_URL%/}"
BACKUP_DIR="${APP_DIR}/.deploy_backups"
LOG_FILE="${BACKUP_DIR}/deploy.log"
LOCK_FILE="/tmp/frankphoto-deploy.lock"
REQ_HASH_FILE="${BACKUP_DIR}/requirements.sha256"

log() {
  printf '[%s] %s\n' "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" "$*"
}

main() {
  exec 9>"$LOCK_FILE"
  if ! flock -w 120 9; then
    log "ERROR: Другой деплой или откат уже выполняется."
    exit 1
  fi

  cd "$APP_DIR"
  local current_commit target_arg target_commit
  current_commit="$(git rev-parse HEAD)"
  target_arg="${1:-previous}"

  if [ "$target_arg" = "previous" ] || [ -z "$target_arg" ]; then
    if [ -f "${BACKUP_DIR}/prev_commit" ]; then
      target_commit="$(tr -d '[:space:]' < "${BACKUP_DIR}/prev_commit")"
    else
      target_commit="$(git rev-parse HEAD~1)"
    fi
  else
    git fetch --prune origin main >/dev/null 2>&1 || true
    target_commit="$(git rev-parse "${target_arg}^{commit}")"
  fi

  if [ -z "$target_commit" ]; then
    log "ERROR: Не удалось определить целевой коммит для отката."
    exit 1
  fi

  log "Откат FrankPhoto: ${current_commit} -> ${target_commit} (без изменения .env, БД и медиа)..."
  git reset --hard "$target_commit"
  chmod +x "${APP_DIR}"/deploy/*.sh 2>/dev/null || true

  if [ -f "${APP_DIR}/requirements.txt" ]; then
    local req_hash saved_hash
    req_hash="$(sha256sum "${APP_DIR}/requirements.txt" | awk '{print $1}')"
    saved_hash="$(cat "$REQ_HASH_FILE" 2>/dev/null || echo "")"
    if [ "$req_hash" != "$saved_hash" ]; then
      log "Синхронизация Python-зависимостей для коммита ${target_commit}..."
      "${VENV_DIR}/bin/pip" install --disable-pip-version-check --no-input -r "${APP_DIR}/requirements.txt"
      printf '%s' "$req_hash" > "$REQ_HASH_FILE"
    fi
  fi

  sudo -n /bin/systemctl restart "$SERVICE_NAME"

  local attempt ok=0
  for attempt in $(seq 1 12); do
    if sudo -n /bin/systemctl is-active --quiet "$SERVICE_NAME"; then
      if curl -fsS --max-time 5 "${LOCAL_BASE_URL}/health" 2>/dev/null | grep -q '"ok"'; then
        ok=1
        break
      fi
    fi
    sleep 2
  done

  if [ "$ok" -ne 1 ]; then
    log "ERROR: Сервис не прошёл проверку здоровья после отката на ${target_commit}."
    exit 1
  fi

  if [ -n "$PUBLIC_HTTPS_URL" ]; then
    curl -fsS --max-time 10 "${PUBLIC_HTTPS_URL}/health" | grep -q '"ok"'
  fi

  mkdir -p "$BACKUP_DIR"
  printf '%s\n' "$current_commit" > "${BACKUP_DIR}/prev_commit"
  printf '%s\n' "$target_commit" > "${BACKUP_DIR}/last_good_commit"
  printf '%s | status=manual_rollback | from=%s | to=%s\n' \
    "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" "$current_commit" "$target_commit" >> "$LOG_FILE"

  log "ROLLBACK SUCCESS: Активная версия ${target_commit}, сервис и HTTPS работают."
}

main "$@"
