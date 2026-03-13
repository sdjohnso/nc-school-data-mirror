#!/usr/bin/env python3
"""
Pull school performance data from NC DPI Report Cards.

This script downloads the NC DPI School Report Card data and extracts
performance grades (A-F), test scores, and growth metrics.

Data source: https://www.dpi.nc.gov/data-reports/school-report-cards
"""

import json
import os
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import HTTPError, URLError

# Add scripts directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import RAW_PERFORMANCE_PATH, PERFORMANCE_YEAR

# NC DPI Report Card data URL
# This URL returns a ZIP file directly
NC_DPI_DATA_URL = "https://www.dpi.nc.gov/src-data-set-2023-2024/open"

# File within the ZIP that contains School Performance Grades
SPG_FILENAME = "rcd_acc_spg2.xlsx"


def download_zip(url: str, output_path: Path) -> bool:
    """Download the NC DPI data ZIP file."""
    print(f"Downloading NC DPI data from {url}...")

    try:
        req = Request(url, headers={"User-Agent": "nc-school-data-mirror/1.0"})
        with urlopen(req, timeout=120) as response:
            data = response.read()

        with open(output_path, "wb") as f:
            f.write(data)

        print(f"  Downloaded {len(data) / 1024 / 1024:.1f} MB")
        return True

    except (HTTPError, URLError) as e:
        print(f"  ERROR downloading: {e}")
        return False


def extract_performance_data(zip_path: Path) -> list:
    """
    Extract performance grade data from the ZIP file.

    Returns list of school performance records.
    """
    print(f"Extracting {SPG_FILENAME}...")

    # We need pandas and openpyxl for Excel files
    try:
        import pandas as pd
    except ImportError:
        print("ERROR: pandas is required. Install with: pip install pandas openpyxl")
        sys.exit(1)

    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            # Extract to temp directory
            with tempfile.TemporaryDirectory() as tmpdir:
                zf.extract(SPG_FILENAME, tmpdir)
                xlsx_path = Path(tmpdir) / SPG_FILENAME

                # Read the Excel file
                df = pd.read_excel(xlsx_path)

                print(f"  Loaded {len(df)} total records")
                print(f"  Years available: {sorted(df['year'].unique())}")

                # Get the latest year
                latest_year = df["year"].max()

                # Filter to latest year and ALL students subgroup
                latest = df[(df["year"] == latest_year) & (df["subgroup"] == "ALL")].copy()

                print(f"  Filtered to {len(latest)} schools for year {latest_year}")

                # Convert to list of dicts with relevant fields
                records = []
                for _, row in latest.iterrows():
                    record = {
                        "agency_code": str(row["agency_code"]),
                        "year": int(row["year"]),
                        "spg_score": float(row["spg_score"]) if pd.notna(row["spg_score"]) else None,
                        "spg_grade": str(row["spg_grade"]) if pd.notna(row["spg_grade"]) else None,
                        "ach_score": float(row["ach_score"]) if pd.notna(row["ach_score"]) else None,
                        "eg_score": float(row["eg_score"]) if pd.notna(row["eg_score"]) else None,
                        "eg_status": str(row["eg_status"]) if pd.notna(row["eg_status"]) else None,
                    }

                    # Add subject-specific scores if available
                    for prefix in ["ma", "rd"]:  # Math, Reading
                        score_key = f"{prefix}gs_score"
                        if score_key in row and pd.notna(row[score_key]):
                            record[f"{prefix}_score"] = float(row[score_key])

                        spg_key = f"{prefix}_spg_score"
                        if spg_key in row and pd.notna(row[spg_key]):
                            record[f"{prefix}_spg_score"] = float(row[spg_key])

                        grade_key = f"{prefix}_spg_grade"
                        if grade_key in row and pd.notna(row[grade_key]):
                            record[f"{prefix}_spg_grade"] = str(row[grade_key])

                    records.append(record)

                return records

    except zipfile.BadZipFile:
        print("  ERROR: Invalid ZIP file")
        return []
    except KeyError as e:
        print(f"  ERROR: Missing expected file in ZIP: {e}")
        return []


def save_performance_data(records: list, output_dir: Path) -> dict:
    """
    Save performance data to JSON file.

    Returns metadata about the pull.
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    # Determine year from data
    year = records[0]["year"] if records else "unknown"

    output_file = output_dir / f"nc_performance_{year}.json"
    metadata_file = output_dir / "last_pull.json"

    # Count grade distribution
    grade_counts = {}
    for r in records:
        grade = r.get("spg_grade") or "No Grade"
        grade_counts[grade] = grade_counts.get(grade, 0) + 1

    # Save records
    with open(output_file, "w") as f:
        json.dump(records, f, indent=2)

    print(f"  Saved {len(records)} schools to {output_file}")

    # Save metadata
    metadata = {
        "source": "NC DPI School Report Cards",
        "source_url": NC_DPI_DATA_URL,
        "data_year": year,
        "last_pull_started": datetime.now(timezone.utc).isoformat(),
        "last_pull_completed": datetime.now(timezone.utc).isoformat(),
        "total_schools": len(records),
        "grade_distribution": dict(sorted(grade_counts.items(), key=lambda x: x[0] or "ZZZ")),
        "status": "success",
    }

    with open(metadata_file, "w") as f:
        json.dump(metadata, f, indent=2)

    return metadata


def main():
    """Main entry point."""
    # Determine repo root
    script_dir = Path(__file__).parent
    repo_root = script_dir.parent
    output_dir = repo_root / RAW_PERFORMANCE_PATH

    print("=" * 60)
    print("NC DPI Performance Data Pull")
    print("=" * 60)
    print(f"Source: NC DPI School Report Cards")
    print(f"URL: {NC_DPI_DATA_URL}")
    print(f"Output: {output_dir}")
    print()

    # Download to temp file
    with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as tmp:
        tmp_path = Path(tmp.name)

    try:
        # Download
        if not download_zip(NC_DPI_DATA_URL, tmp_path):
            return 1

        # Extract performance data
        records = extract_performance_data(tmp_path)
        if not records:
            print("ERROR: No performance data extracted")
            return 1

        # Save
        metadata = save_performance_data(records, output_dir)

        print()
        print("=" * 60)
        print("Pull Complete")
        print("=" * 60)
        print(f"Data year: {metadata['data_year']}")
        print(f"Total schools: {metadata['total_schools']}")
        print(f"Grade distribution:")
        for grade, count in metadata["grade_distribution"].items():
            print(f"  {grade}: {count}")

        return 0

    finally:
        # Cleanup
        if tmp_path.exists():
            tmp_path.unlink()


if __name__ == "__main__":
    sys.exit(main())
