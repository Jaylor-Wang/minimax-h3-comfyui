#!/usr/bin/env python3
"""Download verified MiniMax H3 weights on demand from Hugging Face or a mirror.

Uses only the Python standard library so it works in minimal container images.
Supports HTTP Range resume, atomic .part renames, SHA-256 verification, and
HF_ENDPOINT overrides (e.g. https://hf-mirror.com).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

CHUNK_SIZE = 8 * 1024 * 1024
DEFAULT_MANIFEST = Path(__file__).resolve().parent.parent / "config" / "models.json"


def load_manifest(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(CHUNK_SIZE):
            digest.update(chunk)
    return digest.hexdigest()


def build_url(endpoint: str, repo: str, repo_path: str) -> str:
    base = endpoint.rstrip("/")
    return f"{base}/{repo}/resolve/main/{repo_path}"


def download_file(
    url: str,
    dest: Path,
    expected_size: int | None,
    expected_sha256: str | None,
    token: str | None,
    skip_sha256: bool,
) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        actual_size = dest.stat().st_size
        if expected_size is None or actual_size == expected_size:
            if skip_sha256 or not expected_sha256:
                print(f"[SKIP] {dest} (already present, {actual_size} bytes)")
                return
            actual_hash = sha256_file(dest)
            if actual_hash.lower() == expected_sha256.lower():
                print(f"[SKIP] {dest} (SHA-256 verified)")
                return
            print(f"[WARN] {dest} hash mismatch ({actual_hash}); re-downloading")
        else:
            print(f"[WARN] {dest} size mismatch ({actual_size} != {expected_size}); re-downloading")

    part = dest.with_suffix(dest.suffix + ".part")
    resume_from = part.stat().st_size if part.exists() else 0

    if expected_size is not None and resume_from == expected_size:
        if skip_sha256 or not expected_sha256:
            part.replace(dest)
            print(f"[OK] {dest} (finalized existing .part)")
            return
        print(f"  Verifying existing .part SHA-256 for {dest.name}...")
        actual_hash = sha256_file(part)
        if actual_hash.lower() == expected_sha256.lower():
            part.replace(dest)
            print(f"[OK] {dest} (resumed from verified .part)")
            return
        print(f"[WARN] {part} hash mismatch ({actual_hash}); removing and re-downloading")
        part.unlink(missing_ok=True)
        resume_from = 0
    elif expected_size is not None and resume_from > expected_size:
        print(
            f"[WARN] {part} larger than expected ({resume_from} > {expected_size}); "
            "removing and re-downloading"
        )
        part.unlink(missing_ok=True)
        resume_from = 0

    for attempt in range(2):
        headers = {"User-Agent": "minimax-h3-comfyui/1.0"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        if resume_from > 0:
            headers["Range"] = f"bytes={resume_from}-"

        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                status = getattr(resp, "status", 200)
                if resume_from > 0 and status == 200:
                    # Server ignored Range header; start over to avoid corrupting file.
                    resume_from = 0
                mode = "ab" if resume_from > 0 else "wb"
                total_written = resume_from
                with part.open(mode) as out:
                    while chunk := resp.read(CHUNK_SIZE):
                        out.write(chunk)
                        total_written += len(chunk)
                        if expected_size:
                            pct = (total_written / expected_size) * 100
                            print(
                                f"\r  {dest.name}: {pct:5.1f}% ({total_written}/{expected_size})",
                                end="",
                                flush=True,
                            )
                print()
            break
        except urllib.error.HTTPError as exc:
            if exc.code == 416 and resume_from > 0 and attempt == 0:
                if (
                    not skip_sha256
                    and expected_sha256
                    and part.exists()
                    and sha256_file(part).lower() == expected_sha256.lower()
                ):
                    part.replace(dest)
                    print(f"[OK] {dest} (verified after HTTP 416)")
                    return
                print(
                    f"[WARN] HTTP 416 for {dest.name} at offset {resume_from}; "
                    "removing .part and restarting"
                )
                part.unlink(missing_ok=True)
                resume_from = 0
                continue
            raise RuntimeError(f"HTTP {exc.code} downloading {url}: {exc.reason}") from exc

    actual_part_size = part.stat().st_size
    if expected_size is not None and actual_part_size != expected_size:
        if actual_part_size > expected_size:
            part.unlink(missing_ok=True)
        raise RuntimeError(
            f"Size mismatch for {part}: got {actual_part_size}, expected {expected_size}"
        )

    if not skip_sha256 and expected_sha256:
        print(f"  Verifying SHA-256 for {dest.name}...")
        actual_hash = sha256_file(part)
        if actual_hash.lower() != expected_sha256.lower():
            part.unlink(missing_ok=True)
            raise RuntimeError(
                f"SHA-256 mismatch for {part}: got {actual_hash}, expected {expected_sha256}"
            )

    part.replace(dest)
    print(f"[OK] {dest}")


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Download verified MiniMax H3 models listed in config/models.json."
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=DEFAULT_MANIFEST,
        help="Path to models.json manifest.",
    )
    parser.add_argument(
        "--models-dir",
        type=Path,
        default=Path(os.environ.get("MODELS_DIR", "/root/autodl-tmp/models")),
        help="Target ComfyUI models root directory.",
    )
    parser.add_argument(
        "--group",
        action="append",
        dest="groups",
        help="Model group to download (repeatable). Default: core, te-int8, upscaler, preview.",
    )
    parser.add_argument(
        "--endpoint",
        default=os.environ.get("HF_ENDPOINT", "https://huggingface.co"),
        help="Hugging Face endpoint base URL (e.g. https://hf-mirror.com).",
    )
    parser.add_argument(
        "--token-env",
        default="HF_TOKEN",
        help="Environment variable name holding an optional Hugging Face token.",
    )
    parser.add_argument(
        "--skip-sha256",
        action="store_true",
        help="Skip SHA-256 verification (not recommended).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="List matching files, sizes, and URLs without downloading.",
    )
    parser.add_argument(
        "--list-groups",
        action="store_true",
        help="Print available groups from the manifest and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    manifest = load_manifest(args.manifest)
    models = manifest["models"]

    available_groups = sorted({m["group"] for m in models})
    if args.list_groups:
        for grp in available_groups:
            total = sum(m["size"] for m in models if m["group"] == grp)
            print(f"{grp}: {total / (1024 ** 3):.2f} GiB")
        return 0

    selected_groups = set(args.groups or ["core", "te-int8", "upscaler", "preview"])
    if "all" in selected_groups:
        # Exclude duplicate te-nvfp4 unless explicitly requested to save disk space.
        selected_groups = set(available_groups) - {"te-nvfp4"}
    unknown = selected_groups - set(available_groups)
    if unknown:
        print(f"ERROR: Unknown group(s): {', '.join(sorted(unknown))}", file=sys.stderr)
        print(f"Available groups: {', '.join(available_groups)}", file=sys.stderr)
        return 2

    items = [m for m in models if m["group"] in selected_groups]
    total_bytes = sum(m.get("size", 0) for m in items)
    print(f"Selected groups: {', '.join(sorted(selected_groups))} ({total_bytes / (1024 ** 3):.2f} GiB total)")
    print(f"Target directory: {args.models_dir}")
    print(f"Endpoint: {args.endpoint}")

    if args.dry_run:
        for m in items:
            url = build_url(args.endpoint, m["repo"], m["repo_path"])
            gib = m["size"] / (1024 ** 3)
            print(f"- [{m['group']}] {m['local_path']} ({gib:.2f} GiB) <- {url}")
        return 0

    token = os.environ.get(args.token_env) or None
    for m in items:
        url = build_url(args.endpoint, m["repo"], m["repo_path"])
        dest = args.models_dir / m["local_path"]
        download_file(
            url=url,
            dest=dest,
            expected_size=m.get("size"),
            expected_sha256=m.get("sha256"),
            token=token,
            skip_sha256=args.skip_sha256,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
