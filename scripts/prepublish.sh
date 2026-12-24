#!/usr/bin/env bash
# Sanitize personal data, logs, and credentials before saving a public AutoDL image.
# Defaults to dry-run; pass --apply to perform deletions.
set -euo pipefail

APPLY=0
COMFYUI_DIR="${COMFYUI_DIR:-/root/ComfyUI}"

for arg in "$@"; do
  case "${arg}" in
    --apply) APPLY=1 ;;
    --dry-run) APPLY=0 ;;
    *)
      echo "Usage: $0 [--dry-run | --apply]" >&2
      exit 2
      ;;
  esac
done

TARGETS=(
  "${COMFYUI_DIR}/input"
  "${COMFYUI_DIR}/output"
  "${COMFYUI_DIR}/temp"
  "/root/.bash_history"
  "/root/.cache/huggingface/token"
  "/root/.huggingface/token"
  "/root/.netrc"
  "/root/.git-credentials"
  "/root/comfyui.log"
  "/tmp/autodl.sh.log"
  "/tmp/compshare_start.log"
  "/tmp/comfyui.pid"
)

echo "Mode: $([[ "${APPLY}" -eq 1 ]] && echo 'APPLY' || echo 'DRY-RUN (no files deleted)')"
for path in "${TARGETS[@]}"; do
  if [[ -e "${path}" ]]; then
    if [[ -d "${path}" ]]; then
      echo "  [DIR CONTENTS] ${path}/*"
      if [[ "${APPLY}" -eq 1 ]]; then
        find "${path}" -mindepth 1 -maxdepth 1 -exec rm -rf -- {} +
      fi
    else
      echo "  [FILE] ${path}"
      if [[ "${APPLY}" -eq 1 ]]; then
        rm -f -- "${path}"
      fi
    fi
  fi
done

# Warn if common sensitive or restricted LoRA files are still present in the image.
if [[ -d "${COMFYUI_DIR}/models/loras" ]]; then
  echo "Checking for potentially restricted LoRAs under ${COMFYUI_DIR}/models/loras..."
  find "${COMFYUI_DIR}/models/loras" -iname "*mystic*" -print || true
fi

echo "Manual review checklist before publishing:"
echo "  1. Remove any API keys, SSH private keys (~/.ssh), and personal workflows."
echo "  2. Confirm no large copyrighted weights remain on the system disk if you intend to mount public models instead."
echo "  3. Confirm you have not left .env files or cloud CLI tokens anywhere under /root."
