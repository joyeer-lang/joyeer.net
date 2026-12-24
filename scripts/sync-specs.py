#!/usr/bin/env python3
"""Sync the Joyeer language specification (`specs/`) into this repository.

Downloads only `specs/` from `joyeer-lang/joyeer` via shallow git sparse-checkout
(or copies from a local `joyeer-lang` checkout with `--from-local`).
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


DEFAULT_REPO = "https://github.com/joyeer-lang/joyeer.git"
DEFAULT_REF = "main"


def copy_specs_tree(source_specs: Path, destination: Path) -> int:
    if not source_specs.is_dir():
        raise FileNotFoundError(f"specs directory not found: {source_specs}")

    staging = destination.parent / f".{destination.name}.staging"
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True, exist_ok=True)

    count = 0
    for item in sorted(source_specs.iterdir()):
        if item.is_file() and item.suffix == ".md":
            shutil.copy2(item, staging / item.name)
            count += 1

    if count == 0:
        shutil.rmtree(staging)
        raise RuntimeError(f"no .md files found under {source_specs}")

    if destination.exists():
        shutil.rmtree(destination)
    staging.rename(destination)
    return count


def sync_from_remote(repo_url: str, ref: str, destination: Path) -> int:
    with tempfile.TemporaryDirectory(prefix="joyeer-specs-") as temp_dir:
        checkout = Path(temp_dir) / "joyeer"
        subprocess.run(
            [
                "git",
                "clone",
                "--depth",
                "1",
                "--filter=blob:none",
                "--sparse",
                "--branch",
                ref,
                repo_url,
                str(checkout),
            ],
            check=True,
        )
        subprocess.run(
            ["git", "-C", str(checkout), "sparse-checkout", "set", "specs"],
            check=True,
        )
        return copy_specs_tree(checkout / "specs", destination)


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repo",
        default=DEFAULT_REPO,
        help=f"Git repository URL for joyeer (default: {DEFAULT_REPO})",
    )
    parser.add_argument(
        "--ref",
        default=DEFAULT_REF,
        help=f"Branch or tag to sync (default: {DEFAULT_REF})",
    )
    parser.add_argument(
        "--from-local",
        type=Path,
        default=None,
        help="Copy specs/ from a local joyeer repository checkout or specs directory",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=repo_root / "specs",
        help="Destination directory (default: <repo>/specs)",
    )
    args = parser.parse_args()

    destination = args.output.resolve()
    if args.from_local is not None:
        local_path = args.from_local.resolve()
        source_specs = local_path / "specs" if (local_path / "specs").is_dir() else local_path
        count = copy_specs_tree(source_specs, destination)
        print(f"Synced {count} spec file(s) from {source_specs} -> {destination}")
        return 0

    count = sync_from_remote(args.repo, args.ref, destination)
    print(f"Synced {count} spec file(s) from {args.repo}@{args.ref} -> {destination}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(1)
