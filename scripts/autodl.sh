#!/usr/bin/env bash
# AutoDL official startup hook template.
# Install to /etc/autodl.sh and run: chmod +x /etc/autodl.sh
# Logs are written to /tmp/autodl.sh.log.
set -euo pipefail

LOG_FILE="${AUTODL_HOOK_LOG:-/tmp/autodl.sh.log}"
REPO_DIR="${MINIMAX_H3_REPO_DIR:-/root/minimax-h3-comfyui-autodl}"

{
  echo "[$(date -Is)] Starting AutoDL hook via ${REPO_DIR}/scripts/start.sh"
  if [[ -x "${REPO_DIR}/scripts/start.sh" ]]; then
    bash "${REPO_DIR}/scripts/start.sh"
  else
    echo "[$(date -Is)] ERROR: ${REPO_DIR}/scripts/start.sh not found or not executable"
    exit 1
  fi
} >>"${LOG_FILE}" 2>&1
