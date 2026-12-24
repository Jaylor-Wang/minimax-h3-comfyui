#!/usr/bin/env bash
# CompShare (优云智算) autostart hook template.
# Install to /start.d/ and run: chmod +x /start.d/compshare_start.sh
# CompShare executes executable scripts inside /start.d/ on instance boot.
set -euo pipefail

LOG_FILE="${COMPSHARE_HOOK_LOG:-/tmp/compshare_start.log}"
REPO_DIR="${MINIMAX_H3_REPO_DIR:-/root/minimax-h3-comfyui}"

export COMFY_PORT="${COMFY_PORT:-8188}"
export MODELS_DIR="${MODELS_DIR:-/root/models}"

# Activate a conda environment if requested via CONDA_ENV.
if [[ -n "${CONDA_ENV:-}" ]] && [[ -f /root/miniconda3/etc/profile.d/conda.sh ]]; then
  # Temporarily disable nounset because conda activation hooks may read unset variables.
  set +u
  # shellcheck disable=SC1091
  source /root/miniconda3/etc/profile.d/conda.sh
  conda activate "${CONDA_ENV}"
  set -u
fi

{
  echo "[$(date -Is)] Starting CompShare hook via ${REPO_DIR}/scripts/start.sh (port=${COMFY_PORT})"
  if [[ -x "${REPO_DIR}/scripts/start.sh" ]]; then
    bash "${REPO_DIR}/scripts/start.sh"
  else
    echo "[$(date -Is)] ERROR: ${REPO_DIR}/scripts/start.sh not found or not executable"
    exit 1
  fi
} >>"${LOG_FILE}" 2>&1
