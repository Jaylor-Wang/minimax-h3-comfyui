#!/usr/bin/env bash
# Install verified open-source ComfyUI custom nodes required by the MiniMax H3 workflow.
set -euo pipefail

COMFYUI_DIR="${COMFYUI_DIR:-/root/ComfyUI}"
CUSTOM_NODES_DIR="${COMFYUI_DIR}/custom_nodes"
PYTHON_BIN="${PYTHON_BIN:-python3}"

if [[ ! -d "${CUSTOM_NODES_DIR}" ]]; then
  echo "ERROR: ${CUSTOM_NODES_DIR} not found. Install ComfyUI at ${COMFYUI_DIR} or set COMFYUI_DIR." >&2
  exit 1
fi

REPOS=(
  "https://github.com/kijai/ComfyUI-KJNodes.git"
  "https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite.git"
  "https://github.com/facok/comfyui-SelfLift.git"
  "https://github.com/goohai/Goohaitools-comfyui.git"
)

for url in "${REPOS[@]}"; do
  name="$(basename "${url}" .git)"
  dest="${CUSTOM_NODES_DIR}/${name}"
  if [[ -d "${dest}/.git" ]]; then
    echo "Already installed: ${name} (skipping clone)"
  else
    echo "Cloning ${name} from ${url}..."
    git clone --depth 1 "${url}" "${dest}"
  fi
  if [[ -f "${dest}/requirements.txt" ]]; then
    echo "Installing requirements for ${name}..."
    "${PYTHON_BIN}" -m pip install --no-cache-dir -r "${dest}/requirements.txt"
  fi
done

echo "Done. Note: BlockSparseAttention is built into ComfyUI core."
echo "Optional third-party nodes without verified public GitHub repos (e.g. 忽略多组孤海, TFL Text) are not auto-installed."
