#!/usr/bin/env bash
# Idempotent startup script for ComfyUI on AutoDL.
set -euo pipefail

# Non-interactive boot hooks (e.g. /etc/autodl.sh, /start.d/*.sh) may not load Conda into PATH.
for conda_bin in /root/miniconda3/bin /opt/conda/bin; do
  if [[ -d "${conda_bin}" && ":${PATH}:" != *":${conda_bin}:"* ]]; then
    export PATH="${conda_bin}:${PATH}"
  fi
done

COMFYUI_DIR="${COMFYUI_DIR:-/root/ComfyUI}"
MODELS_DIR="${MODELS_DIR:-/root/autodl-tmp/models}"
PYTHON_BIN="${PYTHON_BIN:-python3}"
COMFY_HOST="${COMFY_HOST:-0.0.0.0}"
COMFY_PORT="${COMFY_PORT:-6006}"
LOG_FILE="${COMFY_LOG_FILE:-/root/comfyui.log}"
PID_FILE="${COMFY_PID_FILE:-/tmp/comfyui.pid}"
EXTRA_ARGS="${COMFY_EXTRA_ARGS:-}"

# Exit cleanly if ComfyUI is already running from this script.
if [[ -f "${PID_FILE}" ]]; then
  OLD_PID="$(cat "${PID_FILE}" 2>/dev/null || true)"
  if [[ -n "${OLD_PID}" ]] && kill -0 "${OLD_PID}" 2>/dev/null; then
    echo "ComfyUI is already running (PID=${OLD_PID})."
    exit 0
  fi
fi

if [[ ! -f "${COMFYUI_DIR}/main.py" ]]; then
  echo "ERROR: ${COMFYUI_DIR}/main.py not found. Set COMFYUI_DIR or install ComfyUI first." >&2
  exit 1
fi

# Symlink external data-disk models into ComfyUI/models when MODELS_DIR exists
# and is distinct from COMFYUI_DIR/models.
if [[ -d "${MODELS_DIR}" ]] && [[ "$(realpath "${MODELS_DIR}")" != "$(realpath "${COMFYUI_DIR}/models" 2>/dev/null || echo "")" ]]; then
  for sub in diffusion_models text_encoders vae latent_upscale_models loras vae_approx; do
    if [[ -d "${MODELS_DIR}/${sub}" ]]; then
      mkdir -p "${COMFYUI_DIR}/models/${sub}"
      for f in "${MODELS_DIR}/${sub}"/*; do
        [[ -e "${f}" ]] || continue
        base="$(basename "${f}")"
        target="${COMFYUI_DIR}/models/${sub}/${base}"
        if [[ ! -e "${target}" && ! -L "${target}" ]]; then
          ln -s "${f}" "${target}"
        fi
      done
    fi
  done
fi

mkdir -p "$(dirname "${LOG_FILE}")"
cd "${COMFYUI_DIR}"

# shellcheck disable=SC2086
nohup "${PYTHON_BIN}" main.py \
  --listen "${COMFY_HOST}" \
  --port "${COMFY_PORT}" \
  ${EXTRA_ARGS} \
  >>"${LOG_FILE}" 2>&1 &

NEW_PID=$!
echo "${NEW_PID}" >"${PID_FILE}"
echo "ComfyUI started (PID=${NEW_PID}) on ${COMFY_HOST}:${COMFY_PORT}, log: ${LOG_FILE}"
