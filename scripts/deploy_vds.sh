#!/usr/bin/env bash
set -euo pipefail

BRANCH="${1:-main}"
APP_DIR="/opt/frankphoto"
VENV_PY="${APP_DIR}/.venv/bin/python"
VENV_PIP="${APP_DIR}/.venv/bin/pip"
SERVICE="frankphoto"
HEALTH_URL="http://127.0.0.1:8000/app"
BACKUP_ROOT="/root/frankphoto_backups"
LOCK_FILE="/var/lock/frankphoto_deploy.lock"

exec 9>"$LOCK_FILE"
if ! flock -n 9; then
  echo "[ERR] Другой процесс развёртывания уже запущен."
  exit 1
fi

cd "$APP_DIR"

if [ ! -d ".git" ]; then
  echo "[ERR] ${APP_DIR} ещё не инициализирована как Git-репозиторий. Сначала запусти setup_github_sync.sh."
  exit 2
fi

PREV_COMMIT="$(git rev-parse HEAD)"
TS="$(date +%Y%m%d_%H%M%S)"
BK_DIR="${BACKUP_ROOT}/deploy_${TS}"
mkdir -p -m 700 "$BK_DIR"

echo "=== [1/7] Резервная копия перед обновлением: ${BK_DIR} ==="
echo "$PREV_COMMIT" > "${BK_DIR}/prev_commit.txt"
cp -p "${APP_DIR}/.env" "${BK_DIR}/.env.bak" 2>/dev/null || true
cp -p "/etc/systemd/system/${SERVICE}.service" "${BK_DIR}/${SERVICE}.service.bak" 2>/dev/null || true
cp -p "/etc/caddy/Caddyfile" "${BK_DIR}/Caddyfile.bak" 2>/dev/null || true

"$VENV_PY" - "$APP_DIR" "$BK_DIR" << 'PYEOF'
import glob, os, sqlite3, sys
app_dir, bk_dir = sys.argv[1], sys.argv[2]
dbs = sorted(set(
    glob.glob(os.path.join(app_dir, "**", "*.db"), recursive=True)
    + glob.glob(os.path.join(app_dir, "**", "*.sqlite*"), recursive=True)
))
for db in dbs:
    if db.endswith(("-wal", "-shm", "-journal")) or "/.venv/" in db:
        continue
    dst = os.path.join(bk_dir, os.path.basename(db))
    src_con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    dst_con = sqlite3.connect(dst)
    with dst_con:
        src_con.backup(dst_con)
    src_con.close()
    dst_con.close()
    print(f"DB backup OK: {dst}")
PYEOF

rollback() {
  echo "!!! [ROLLBACK] Обнаружена ошибка — возвращаю коммит ${PREV_COMMIT} !!!"
  cd "$APP_DIR"
  git reset --hard "$PREV_COMMIT"
  systemctl restart "$SERVICE" || true
  sleep 5
  echo "Rollback status: service=$(systemctl is-active "$SERVICE" || true)"
}

echo "=== [2/7] Получение новой версии из origin/${BRANCH} ==="
REQ_HASH_BEFORE="$(sha256sum "${APP_DIR}/requirements.txt" 2>/dev/null | awk '{print $1}' || true)"
git fetch origin "$BRANCH"
git reset --hard "origin/${BRANCH}"
NEW_COMMIT="$(git rev-parse HEAD)"
echo "Commit: ${PREV_COMMIT:0:8} -> ${NEW_COMMIT:0:8}"

echo "=== [3/7] Проверка Python-синтаксиса и smoke-тестов на VDS ==="
if ! "$VENV_PY" -W error::SyntaxWarning -m compileall -q "${APP_DIR}/bot" "${APP_DIR}/api" "${APP_DIR}/run_vps.py" 2>/dev/null; then
  rollback
  exit 10
fi
if [ -f "${APP_DIR}/scripts/smoke_test.py" ]; then
  if ! "$VENV_PY" "${APP_DIR}/scripts/smoke_test.py"; then
    rollback
    exit 11
  fi
fi

echo "=== [4/7] Обновление зависимостей (если изменился requirements.txt) ==="
REQ_HASH_AFTER="$(sha256sum "${APP_DIR}/requirements.txt" 2>/dev/null | awk '{print $1}' || true)"
if [ -f "${APP_DIR}/requirements.txt" ] && [ "$REQ_HASH_BEFORE" != "$REQ_HASH_AFTER" ]; then
  if ! "$VENV_PIP" install -r "${APP_DIR}/requirements.txt"; then
    rollback
    exit 12
  fi
else
  echo "requirements.txt без изменений — пропуск pip install."
fi

echo "=== [5/7] Перезапуск службы ${SERVICE} ==="
RESTART_SINCE="$(date '+%Y-%m-%d %H:%M:%S')"
systemctl restart "$SERVICE"

echo "=== [6/7] Проверка готовности службы и HTTP ${HEALTH_URL} ==="
OK=0
for i in $(seq 1 15); do
  sleep 2
  SVC_ST="$(systemctl is-active "$SERVICE" || true)"
  HTTP_CODE="$(curl -s -o /dev/null -w '%{http_code}' --max-time 4 "$HEALTH_URL" || echo '000')"
  PROC_CNT="$(pgrep -fc 'run_vps.py' || echo '0')"
  echo "  Попытка ${i}/15: service=${SVC_ST}, http=${HTTP_CODE}, procs=${PROC_CNT}"
  if [ "$SVC_ST" = "active" ] && [ "$HTTP_CODE" = "200" ] && [ "$PROC_CNT" -eq 1 ]; then
    OK=1
    break
  fi
done

if [ "$OK" -ne 1 ]; then
  journalctl -u "$SERVICE" --since "$RESTART_SINCE" --no-pager -n 30 || true
  rollback
  exit 20
fi

echo "=== [7/7] Проверка логов на критические ошибки старта ==="
if journalctl -u "$SERVICE" --since "$RESTART_SINCE" --no-pager | grep -qE "ConfigError|Traceback \(most recent call last\)|OSError: \[Errno 24\]"; then
  echo "[ERR] В логах после запуска найдены критические ошибки:"
  journalctl -u "$SERVICE" --since "$RESTART_SINCE" --no-pager -n 30
  rollback
  exit 21
fi

echo "[SUCCESS] Развёртывание ${NEW_COMMIT:0:8} успешно завершено и подтверждено (HTTP 200)."
