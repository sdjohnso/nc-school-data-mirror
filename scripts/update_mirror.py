#!/usr/bin/env python3
"""
NC School Data Mirror - Main Orchestrator

This script runs the complete data pipeline:
1. Pull school directory data from Urban Institute
2. Pull performance data from NC DPI
3. Merge the datasets
4. Generate output files

Usage:
    python update_mirror.py              # Run full update
    python update_mirror.py --directory  # Only pull directory
    python update_mirror.py --performance # Only pull performance
    python update_mirror.py --generate   # Only regenerate outputs (no pull)
"""

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path


def run_script(script_name: str, repo_root: Path) -> tuple:
    """
    Run a script and return (success, duration).
    """
    script_path = repo_root / "scripts" / script_name

    start = time.time()
    try:
        result = subprocess.run(
            [sys.executable, str(script_path)],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            timeout=600,  # 10 minute timeout
        )

        duration = time.time() - start

        if result.returncode != 0:
            print(f"  FAILED ({duration:.1f}s)")
            print(f"  stdout: {result.stdout[-500:] if result.stdout else 'none'}")
            print(f"  stderr: {result.stderr[-500:] if result.stderr else 'none'}")
            return False, duration

        print(f"  OK ({duration:.1f}s)")
        return True, duration

    except subprocess.TimeoutExpired:
        duration = time.time() - start
        print(f"  TIMEOUT ({duration:.1f}s)")
        return False, duration
    except Exception as e:
        duration = time.time() - start
        print(f"  ERROR: {e}")
        return False, duration


def update_run_log(repo_root: Path, run_info: dict):
    """Update the run log with this run's info."""
    log_file = repo_root / "raw" / "run_log.json"

    # Load existing log
    runs = []
    if log_file.exists():
        try:
            with open(log_file) as f:
                data = json.load(f)
                runs = data.get("runs", [])
        except:
            runs = []

    # Add this run
    runs.insert(0, run_info)

    # Keep last 30 runs
    runs = runs[:30]

    # Save
    log_file.parent.mkdir(parents=True, exist_ok=True)
    with open(log_file, "w") as f:
        json.dump({"runs": runs}, f, indent=2)


def main():
    parser = argparse.ArgumentParser(description="NC School Data Mirror Updater")
    parser.add_argument("--directory", action="store_true", help="Only pull directory data")
    parser.add_argument("--performance", action="store_true", help="Only pull performance data")
    parser.add_argument("--generate", action="store_true", help="Only regenerate outputs (no pull)")
    args = parser.parse_args()

    # Determine repo root
    script_dir = Path(__file__).parent
    repo_root = script_dir.parent

    print("=" * 70)
    print("NC School Data Mirror - Update")
    print("=" * 70)
    print(f"Time: {datetime.now(timezone.utc).isoformat()}")
    print(f"Repo: {repo_root}")
    print()

    # Track run info
    run_info = {
        "started": datetime.now(timezone.utc).isoformat(),
        "status": "running",
        "scripts": {},
    }

    total_start = time.time()
    all_success = True

    # Determine which steps to run
    run_directory = not args.performance and not args.generate
    run_performance = not args.directory and not args.generate
    run_merge = True
    run_output = True

    # If specific flags are set, adjust
    if args.directory:
        run_directory = True
        run_performance = False
    if args.performance:
        run_performance = True
        run_directory = False
    if args.generate:
        run_directory = False
        run_performance = False

    # Step 1: Pull directory data
    if run_directory:
        print("Step 1: Pulling directory data from Urban Institute...")
        success, duration = run_script("pull_directory.py", repo_root)
        run_info["scripts"]["pull_directory"] = {"success": success, "duration": duration}
        if not success:
            all_success = False
            print("  WARNING: Directory pull failed, continuing with existing data")
        print()

    # Step 2: Pull performance data
    if run_performance:
        print("Step 2: Pulling performance data from NC DPI...")
        success, duration = run_script("pull_performance.py", repo_root)
        run_info["scripts"]["pull_performance"] = {"success": success, "duration": duration}
        if not success:
            all_success = False
            print("  WARNING: Performance pull failed, continuing with existing data")
        print()

    # Step 3: Merge datasets
    if run_merge:
        print("Step 3: Merging datasets...")
        success, duration = run_script("merge_data.py", repo_root)
        run_info["scripts"]["merge_data"] = {"success": success, "duration": duration}
        if not success:
            all_success = False
            print("  ERROR: Merge failed")
            run_info["status"] = "failed"
            run_info["completed"] = datetime.now(timezone.utc).isoformat()
            update_run_log(repo_root, run_info)
            return 1
        print()

    # Step 4: Generate outputs
    if run_output:
        print("Step 4: Generating output files...")
        success, duration = run_script("generate_output.py", repo_root)
        run_info["scripts"]["generate_output"] = {"success": success, "duration": duration}
        if not success:
            all_success = False
            print("  ERROR: Output generation failed")
            run_info["status"] = "failed"
            run_info["completed"] = datetime.now(timezone.utc).isoformat()
            update_run_log(repo_root, run_info)
            return 1
        print()

    # Complete
    total_duration = time.time() - total_start
    run_info["completed"] = datetime.now(timezone.utc).isoformat()
    run_info["total_duration"] = total_duration
    run_info["status"] = "success" if all_success else "partial"

    update_run_log(repo_root, run_info)

    print("=" * 70)
    print("Update Complete")
    print("=" * 70)
    print(f"Status: {'SUCCESS' if all_success else 'PARTIAL (some steps failed)'}")
    print(f"Total duration: {total_duration:.1f}s")
    print()

    # Show output files
    data_dir = repo_root / "data"
    if data_dir.exists():
        schools_file = data_dir / "schools.json"
        if schools_file.exists():
            size_mb = schools_file.stat().st_size / 1024 / 1024
            print(f"Output: {schools_file} ({size_mb:.2f} MB)")

    return 0 if all_success else 1


if __name__ == "__main__":
    sys.exit(main())
