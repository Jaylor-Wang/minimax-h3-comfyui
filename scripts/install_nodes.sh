#!/usr/bin/env bash
# Install verified open-source ComfyUI custom nodes required by the MiniMax H3 workflow.
set -euo pipefail

# Non-interactive shells on AutoDL/CompShare may not load Conda into PATH.
for conda_bin in /root/miniconda3/bin /opt/conda/bin; do
  if [[ -d "${conda_bin}" && ":${PATH}:" != *":${conda_bin}:"* ]]; then
    export PATH="${conda_bin}:${PATH}"
  fi
done

COMFYUI_DIR="${COMFYUI_DIR:-/root/ComfyUI}"
CUSTOM_NODES_DIR="${COMFYUI_DIR}/custom_nodes"
PYTHON_BIN="${PYTHON_BIN:-python3}"
PIP_INDEX_URL="${PIP_INDEX_URL:-https://pypi.tuna.tsinghua.edu.cn/simple}"
GIT_MIRROR_PREFIX="${GIT_MIRROR_PREFIX:-}"
INSTALL_OPTIONAL_NODES="${INSTALL_OPTIONAL_NODES:-0}"

if [[ ! -d "${CUSTOM_NODES_DIR}" ]]; then
  echo "ERROR: ${CUSTOM_NODES_DIR} not found. Install ComfyUI at ${COMFYUI_DIR} or set COMFYUI_DIR." >&2
  exit 1
fi

REQUIRED_REPOS=(
  "https://github.com/kijai/ComfyUI-KJNodes.git"
  "https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite.git"
  "https://github.com/facok/comfyui-SelfLift.git"
)

OPTIONAL_REPOS=(
  "https://github.com/goohai/Goohaitools-comfyui.git"
)

REPOS=("${REQUIRED_REPOS[@]}")
if [[ "${INSTALL_OPTIONAL_NODES}" == "1" ]]; then
  REPOS+=("${OPTIONAL_REPOS[@]}")
fi

clone_repo() {
  local url="$1"
  local dest="$2"
  if [[ -f "${dest}/.git/HEAD" ]]; then
    echo "Already installed: $(basename "${dest}") (skipping clone)"
    return 0
  fi
  rm -rf "${dest}"
  if [[ -n "${GIT_MIRROR_PREFIX}" ]]; then
    echo "Cloning $(basename "${dest}") via ${GIT_MIRROR_PREFIX}${url}..."
    if git clone --depth 1 "${GIT_MIRROR_PREFIX}${url}" "${dest}"; then
      git -C "${dest}" remote set-url origin "${url}"
      return 0
    fi
    echo "Mirror clone failed; falling back to direct GitHub..." >&2
    rm -rf "${dest}"
  fi
  echo "Cloning $(basename "${dest}") from ${url}..."
  git clone --depth 1 "${url}" "${dest}"
}

install_reqs() {
  local req_file="$1"
  local filtered
  filtered="$(mktemp /tmp/node_reqs.XXXXXX.txt)"
  # Preserve the base image's CUDA PyTorch stack.
  grep -Ev '^(torch|torchvision|torchaudio)([<>=!~ ]|$)' "${req_file}" > "${filtered}" || true
  if [[ -s "${filtered}" ]]; then
    if command -v uv >/dev/null 2>&1; then
      uv pip install --system --no-cache --default-index "${PIP_INDEX_URL}" -r "${filtered}"
    else
      "${PYTHON_BIN}" -m pip install --no-cache-dir -i "${PIP_INDEX_URL}" -r "${filtered}"
    fi
  fi
  rm -f "${filtered}"
}

for url in "${REPOS[@]}"; do
  name="$(basename "${url}" .git)"
  dest="${CUSTOM_NODES_DIR}/${name}"
  clone_repo "${url}" "${dest}"
  if [[ -f "${dest}/requirements.txt" ]]; then
    echo "Installing requirements for ${name} (index: ${PIP_INDEX_URL})..."
    install_reqs "${dest}/requirements.txt"
  fi
done

echo "Done. Note: BlockSparseAttention and PrimitiveStringMultiline are built into ComfyUI core."
if [[ "${INSTALL_OPTIONAL_NODES}" != "1" ]]; then
  echo "Optional node Goohaitools-comfyui skipped by default (set INSTALL_OPTIONAL_NODES=1 to include)."
fi
echo "Optional third-party nodes without verified public GitHub repos (e.g. 忽略多组孤海, TFL Text) are not auto-installed."
