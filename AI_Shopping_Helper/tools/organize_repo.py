"""Non-destructive repository organizer (dry-run by default).

Usage:
  python tools/organize_repo.py        # shows proposed moves
  python tools/organize_repo.py --apply   # performs moves

This script groups helper scripts, start scripts, and tests into structured folders
without touching core application code under `backend/` and `frontend-nextjs/`.
"""
from __future__ import annotations
import os
import shutil
from pathlib import Path
import argparse

ROOT = Path(__file__).resolve().parents[1]

MOVES = []

# Top-level helpers -> maintenance/
maint = ROOT / "maintenance"
scripts = ROOT / "scripts"
tests = ROOT / "tests"
tools_dir = ROOT / "tools"

def plan_moves():
    candidates = list(ROOT.glob("start_*.ps1")) + list(ROOT.glob("*.ps1"))
    candidates += list(ROOT.glob("build_faiss_index*.py"))
    candidates += list(ROOT.glob("add_*.py"))
    candidates += list(ROOT.glob("test_*.py"))
    candidates += list(ROOT.glob("cleanup_logs"))

    for p in candidates:
        if p.name.startswith("test_") and p.suffix == ".py":
            dest = tests / p.name
        elif p.name.startswith("start_") or p.suffix == ".ps1":
            dest = scripts / p.name
        elif p.name.startswith("build_") or p.name.startswith("add_") or p.name == "clean_cache.ps1":
            dest = maint / p.name
        elif p.name == "cleanup_logs":
            dest = maint / "cleanup_logs"
        else:
            dest = tools_dir / p.name

        MOVES.append((p, dest))

def show_plan():
    print("Planned moves (dry-run):")
    for src, dst in MOVES:
        print(f"  {src.relative_to(ROOT)}  ->  {dst.relative_to(ROOT)}")

def apply_plan():
    for src, dst in MOVES:
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            # move directory
            if dst.exists():
                print(f"Skipping move, destination exists: {dst}")
                continue
            shutil.move(str(src), str(dst))
            print(f"Moved dir: {src} -> {dst}")
        else:
            if dst.exists():
                print(f"Skipping move, destination exists: {dst}")
                continue
            shutil.move(str(src), str(dst))
            print(f"Moved file: {src} -> {dst}")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true", help="Apply the planned moves")
    parser.add_argument("--yes", action="store_true", help="Do not prompt for confirmation when applying")
    args = parser.parse_args()

    plan_moves()
    show_plan()

    if args.apply:
        if not args.yes:
            confirm = input("Proceed with these moves? This will move files on disk. (yes/no): ")
            if confirm.lower() not in ("y","yes"):
                print("Aborted by user.")
                return
        apply_plan()
        print("Reorganization complete. Review the repo and run tests.")

if __name__ == "__main__":
    main()
