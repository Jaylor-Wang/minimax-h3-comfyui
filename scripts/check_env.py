#!/usr/bin/env python3
"""Environment and readiness check for MiniMax H3 ComfyUI on AutoDL."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

DEFAULT_MANIFEST = Path(__file__).resolve().parent.parent / "config" / "models.json"
REQUIRED_NODES = [
    "ComfyUI-KJNodes",
    "ComfyUI-VideoHelperSuite",
    "comfyui-SelfLift",
]
OPTIONAL_NODES = [
    "Goohaitools-comfyui",
]


def check_torch_cuda() -> dict:
    info: dict[str, object] = {"torch": None, "cuda_available": False, "gpu": None, "vram_gb": None}
    try:
        import torch  # type: ignore[import-not-found]  # ty: ignore[unresolved-import]

        info["torch"] = torch.__version__
        info["cuda_version"] = torch.version.cuda
        info["cuda_available"] = bool(torch.cuda.is_available())
        if torch.cuda.is_available():
            props = torch.cuda.get_device_properties(0)
            info["gpu"] = props.name
            info["vram_gb"] = round(props.total_memory / (1024 ** 3), 2)
    except Exception as exc:
        info["error"] = str(exc)
    return info


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Check AutoDL ComfyUI environment for MiniMax H3.")
    parser.add_argument(
        "--comfyui-dir",
        type=Path,
        default=Path(os.environ.get("COMFYUI_DIR", "/root/ComfyUI")),
    )
    parser.add_argument(
        "--models-dir",
        type=Path,
        default=Path(os.environ.get("MODELS_DIR", "/root/autodl-tmp/models")),
    )
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--json", action="store_true", help="Output structured JSON report.")
    args = parser.parse_args(argv)

    issues: list[str] = []
    warnings: list[str] = []

    gpu = check_torch_cuda()
    if gpu.get("torch") is None:
        warnings.append("PyTorch not importable in this Python interpreter.")
    elif not gpu.get("cuda_available"):
        warnings.append("CUDA is not available (expected if running in GPU-less mode).")

    disk_target = args.models_dir if args.models_dir.exists() else Path("/")
    disk = shutil.disk_usage(disk_target)
    free_gb = round(disk.free / (1024 ** 3), 2)

    autodl_hook = Path("/etc/autodl.sh")
    autodl_hook_ok = autodl_hook.exists() and os.access(autodl_hook, os.X_OK)
    compshare_dir = Path("/start.d")
    compshare_hook_ok = compshare_dir.is_dir() and any(
        p.is_file() and os.access(p, os.X_OK) for p in compshare_dir.glob("*.sh")
    )
    if not autodl_hook_ok and not compshare_hook_ok:
        warnings.append(
            "No executable autostart hook found (/etc/autodl.sh or /start.d/*.sh); optional unless using platform autostart."
        )

    nodes_dir = args.comfyui_dir / "custom_nodes"
    node_status: dict[str, bool] = {}
    for name in REQUIRED_NODES:
        present = (nodes_dir / name).exists()
        node_status[name] = present
        if not present:
            issues.append(f"Missing required custom node: {nodes_dir / name}")
    for name in OPTIONAL_NODES:
        node_status[name] = (nodes_dir / name).exists()

    with args.manifest.open("r", encoding="utf-8") as fh:
        manifest = json.load(fh)

    model_status: list[dict[str, object]] = []
    te_found = False
    for m in manifest["models"]:
        rel = m["local_path"]
        p_ext = args.models_dir / rel
        p_comfy = args.comfyui_dir / "models" / rel
        found_at = str(p_ext) if p_ext.exists() else (str(p_comfy) if p_comfy.exists() else None)
        if m["group"].startswith("te-") and found_at:
            te_found = True
        if m["group"] == "core" and not found_at:
            issues.append(f"Missing core model: {rel}")
        model_status.append({"id": m["id"], "group": m["group"], "found_at": found_at})

    if not te_found:
        issues.append("Missing text encoder (need either te-int8 or te-nvfp4).")

    report = {
        "python": sys.version.split()[0],
        "gpu": gpu,
        "disk_free_gb": free_gb,
        "disk_target": str(disk_target),
        "autodl_hook_executable": autodl_hook_ok,
        "compshare_hook_executable": compshare_hook_ok,
        "nodes": node_status,
        "models": model_status,
        "issues": issues,
        "warnings": warnings,
    }

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"Python: {report['python']}")
        print(f"GPU: {gpu}")
        print(f"Disk free ({disk_target}): {free_gb} GiB")
        print(f"AutoDL hook (/etc/autodl.sh): {'OK' if autodl_hook_ok else 'MISSING/NOT EXEC'}")
        print(f"CompShare hook (/start.d/*.sh): {'OK' if compshare_hook_ok else 'MISSING/NOT EXEC'}")
        print("Nodes:")
        for k, v in node_status.items():
            print(f"  - {k}: {'OK' if v else 'MISSING'}")
        print("Models:")
        for item in model_status:
            print(f"  - [{item['group']}] {item['id']}: {item['found_at'] or 'MISSING'}")
        for w in warnings:
            print(f"[WARN] {w}")
        for err in issues:
            print(f"[FAIL] {err}")

    return 1 if issues else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
