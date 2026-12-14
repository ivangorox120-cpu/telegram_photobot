#!/usr/bin/env bash
# Одноразовая настройка FirstVDS (45.130.171.216) для автоматического GitHub Actions CI/CD.
# Запускать один раз на сервере от имени root:
#   sudo bash /opt/frankphoto/deploy/setup_vds_cicd.sh
set -euo pipefail

APP_DIR="${APP_DIR:-/opt/frankphoto}"
REPO_URL="${REPO_URL:-https://github.com/ivangorox120-cpu/telegram_photobot.git}"
BRANCH="${BRANCH:-main}"
DEPLOY_USER="${DEPLOY_USER:-fpdeploy}"
SERVICE_NAME="${SERVICE_NAME:-frankphoto.service}"
PUBLIC_HTTPS_URL="${PUBLIC_HTTPS_URL:-https://45-130-171-216.sslip.io}"

if [ "$(id -u)" -ne 0 ]; then
  echo "ERROR: Запустите этот скрипт от имени root (sudo bash $0)."
  exit 1
fi

echo "=== 1. Создание выделенного пользователя деплоя (${DEPLOY_USER}) ==="
if ! id -u "$DEPLOY_USER" >/dev/null 2>&1; then
  useradd --create-home --shell /bin/bash "$DEPLOY_USER"
  passwd -l "$DEPLOY_USER" >/dev/null 2>&1 || true
  echo "Создан пользователь ${DEPLOY_USER} (вход только по SSH-ключу)."
else
  echo "Пользователь ${DEPLOY_USER} уже существует."
fi

echo "=== 2. Выдача минимальных прав sudoers для ${DEPLOY_USER} ==="
SUDOERS_FILE="/etc/sudoers.d/${DEPLOY_USER}-frankphoto"
cat > "$SUDOERS_FILE" <<EOF
# Минимальные права для CI/CD деплоя FrankPhoto
${DEPLOY_USER} ALL=(root) NOPASSWD: /bin/systemctl restart ${SERVICE_NAME}
${DEPLOY_USER} ALL=(root) NOPASSWD: /bin/systemctl status ${SERVICE_NAME}
${DEPLOY_USER} ALL=(root) NOPASSWD: /bin/systemctl is-active ${SERVICE_NAME}
${DEPLOY_USER} ALL=(root) NOPASSWD: /bin/systemctl show -p MainPID --value ${SERVICE_NAME}
${DEPLOY_USER} ALL=(root) NOPASSWD: /bin/systemctl show -p SubState --value ${SERVICE_NAME}
${DEPLOY_USER} ALL=(root) NOPASSWD: /bin/journalctl -u ${SERVICE_NAME} *
EOF
chmod 440 "$SUDOERS_FILE"
visudo -cf "$SUDOERS_FILE"

echo "=== 3. Генерация отдельного SSH-ключа ed25519 для GitHub Actions ==="
SSH_DIR="/home/${DEPLOY_USER}/.ssh"
KEY_PATH="${SSH_DIR}/github_actions_ed25519"
mkdir -p "$SSH_DIR"
chmod 700 "$SSH_DIR"

if [ ! -f "$KEY_PATH" ]; then
  ssh-keygen -t ed25519 -N "" -C "github-actions-frankphoto-deploy" -f "$KEY_PATH" >/dev/null
fi

PUB_KEY="$(cat "${KEY_PATH}.pub")"
AUTH_KEYS="${SSH_DIR}/authorized_keys"
touch "$AUTH_KEYS"
if ! grep -Fq "$PUB_KEY" "$AUTH_KEYS"; then
  printf 'no-port-forwarding,no-X11-forwarding,no-agent-forwarding %s\n' "$PUB_KEY" >> "$AUTH_KEYS"
fi
chmod 600 "$AUTH_KEYS" "$KEY_PATH"
chmod 644 "${KEY_PATH}.pub"
chown -R "${DEPLOY_USER}:${DEPLOY_USER}" "$SSH_DIR"

echo "=== 4. Безопасная привязка ${APP_DIR} к GitHub (${REPO_URL}) ==="
mkdir -p "$APP_DIR"
cd "$APP_DIR"

if [ -f "${APP_DIR}/.env" ]; then
  mkdir -p "${APP_DIR}/.deploy_backups"
  cp -p "${APP_DIR}/.env" "${APP_DIR}/.deploy_backups/env_before_cicd_setup.bak"
  chmod 600 "${APP_DIR}/.deploy_backups/env_before_cicd_setup.bak"
  echo "Резервная копия .env сохранена в ${APP_DIR}/.deploy_backups/env_before_cicd_setup.bak"
fi

if [ ! -d "${APP_DIR}/.git" ]; then
  git init -b "$BRANCH"
  git remote add origin "$REPO_URL"
  git fetch origin "$BRANCH"
  # Мягкая привязка без удаления .env, .venv, БД, медиа и run_vps.py
  git reset --mixed "origin/${BRANCH}"
  git checkout -B "$BRANCH"
  git branch --set-upstream-to="origin/${BRANCH}" "$BRANCH"
  echo "Репозиторий привязан к origin/${BRANCH} с сохранением всех локальных файлов."
else
  git remote set-url origin "$REPO_URL"
  git fetch origin "$BRANCH"
  echo "Существующий Git-репозиторий обновлён (remote origin -> ${REPO_URL})."
fi

chmod +x "${APP_DIR}"/deploy/*.sh 2>/dev/null || true

# Владение проектом для пользователя деплоя (при этом .env остаётся защищённым 640/600)
chown -R "${DEPLOY_USER}:${DEPLOY_USER}" "$APP_DIR"
if [ -f "${APP_DIR}/.env" ]; then
  chmod 640 "${APP_DIR}/.env"
fi
git config --system --add safe.directory "$APP_DIR" 2>/dev/null || true

echo ""
echo "=================================================================="
echo "НАСТРОЙКА VDS ЗАВЕРШЕНА! Добавьте в GitHub -> Settings -> Secrets:"
echo "=================================================================="
echo "VPS_HOST          = 45.130.171.216"
echo "VPS_USER          = ${DEPLOY_USER}"
echo "VPS_PORT          = 22"
echo "PUBLIC_HTTPS_URL  = ${PUBLIC_HTTPS_URL}"
echo ""
echo "--- VPS_KNOWN_HOSTS (скопируйте целиком) ---"
ssh-keyscan -p 22 -H 45.130.171.216 2>/dev/null || ssh-keyscan -p 22 45.130.171.216
echo ""
echo "--- VPS_SSH_KEY (скопируйте целиком от BEGIN до END, затем удалите файл с VDS) ---"
cat "$KEY_PATH"
echo ""
echo "После копирования VPS_SSH_KEY в GitHub Secrets удалите приватный ключ с сервера:"
echo "  rm -f ${KEY_PATH}"
echo "=================================================================="
