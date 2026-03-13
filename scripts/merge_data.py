#!/usr/bin/env python3
"""
Merge Urban Institute directory data with NC DPI performance data.

The key insight: NC DPI agency_code matches Urban Institute seasch (with hyphen removed).
Example: NC DPI "740324" matches UI "740-324"

This creates a unified dataset with both directory info and performance grades.
"""

import json
import os
import sys
from pathlib import Path

# Add scripts directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import RAW_DIRECTORY_PATH, RAW_PERFORMANCE_PATH, DATA_OUTPUT_PATH


def load_directory_data(repo_root: Path) -> dict:
    """
    Load Urban Institute directory data.

    Returns dict keyed by agency_code (seasch without hyphen).
    """
    directory_dir = repo_root / RAW_DIRECTORY_PATH

    # Find the most recent directory file
    files = list(directory_dir.glob("nc_schools_*.json"))
    if not files:
        raise FileNotFoundError(f"No directory files found in {directory_dir}")

    latest_file = sorted(files)[-1]
    print(f"Loading directory data from {latest_file.name}...")

    with open(latest_file) as f:
        schools = json.load(f)

    # Create lookup by agency_code (seasch without hyphen)
    lookup = {}
    for school in schools:
        seasch = school.get("seasch", "")
        if seasch:
            agency_code = seasch.replace("-", "")
            lookup[agency_code] = school

    print(f"  Loaded {len(lookup)} schools with valid seasch")
    return lookup


def load_performance_data(repo_root: Path) -> dict:
    """
    Load NC DPI performance data.

    Returns dict keyed by agency_code.
    """
    performance_dir = repo_root / RAW_PERFORMANCE_PATH

    # Find the most recent performance file
    files = list(performance_dir.glob("nc_performance_*.json"))
    if not files:
        raise FileNotFoundError(f"No performance files found in {performance_dir}")

    latest_file = sorted(files)[-1]
    print(f"Loading performance data from {latest_file.name}...")

    with open(latest_file) as f:
        records = json.load(f)

    # Create lookup by agency_code
    lookup = {}
    for record in records:
        agency_code = record.get("agency_code", "")
        if agency_code:
            lookup[agency_code] = record

    print(f"  Loaded {len(lookup)} performance records")
    return lookup


def merge_datasets(directory: dict, performance: dict) -> list:
    """
    Merge directory and performance data.

    Returns list of merged school records.
    """
    print("Merging datasets...")

    merged = []
    matched = 0
    no_performance = 0

    for agency_code, school in directory.items():
        # Start with directory data
        record = {
            # Identifiers
            "nces_id": school.get("ncessch"),
            "agency_code": agency_code,
            "state_school_id": school.get("seasch"),

            # Basic info
            "name": school.get("school_name"),
            "district": school.get("lea_name"),

            # Location
            "address": school.get("street_location"),
            "city": school.get("city_location"),
            "state": school.get("state_location", "NC"),
            "zip": school.get("zip_location"),
            "latitude": school.get("latitude"),
            "longitude": school.get("longitude"),
            "phone": school.get("phone"),

            # County
            "county_fips": school.get("county_code"),
            "county": school.get("county_name"),

            # School characteristics
            "grade_span": school.get("grade_span"),
            "lowest_grade": school.get("lowest_grade_offered"),
            "highest_grade": school.get("highest_grade_offered"),
            "school_level": school.get("school_level_name"),
            "is_charter": school.get("is_charter", False),
            "is_magnet": school.get("is_magnet", False),

            # Enrollment and staffing
            "enrollment": school.get("enrollment"),
            "teachers_fte": school.get("teachers_fte"),
            "student_teacher_ratio": school.get("student_teacher_ratio"),

            # Demographics
            "free_reduced_lunch_pct": school.get("free_reduced_lunch_pct"),

            # Status
            "status": school.get("status", "active"),

            # Performance (will be filled if available)
            "performance": None,
        }

        # Try to match performance data
        perf = performance.get(agency_code)
        if perf:
            matched += 1
            record["performance"] = {
                "year": perf.get("year"),
                "grade": perf.get("spg_grade"),
                "score": perf.get("spg_score"),
                "achievement_score": perf.get("ach_score"),
                "growth_score": perf.get("eg_score"),
                "growth_status": perf.get("eg_status"),
                "math_score": perf.get("ma_score"),
                "math_spg_score": perf.get("ma_spg_score"),
                "reading_score": perf.get("rd_score"),
                "reading_spg_score": perf.get("rd_spg_score"),
            }
        else:
            no_performance += 1

        merged.append(record)

    print(f"  Merged {len(merged)} schools")
    print(f"  With performance data: {matched}")
    print(f"  Without performance data: {no_performance}")

    return merged


def save_merged_data(records: list, repo_root: Path) -> str:
    """
    Save merged data to output directory.

    Returns path to saved file.
    """
    output_dir = repo_root / DATA_OUTPUT_PATH
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / "merged_schools.json"

    with open(output_file, "w") as f:
        json.dump(records, f, indent=2)

    print(f"  Saved {len(records)} merged records to {output_file}")
    return str(output_file)


def main():
    """Main entry point."""
    script_dir = Path(__file__).parent
    repo_root = script_dir.parent

    print("=" * 60)
    print("Merge School Data")
    print("=" * 60)
    print()

    try:
        # Load both datasets
        directory = load_directory_data(repo_root)
        performance = load_performance_data(repo_root)

        # Merge
        merged = merge_datasets(directory, performance)

        # Save
        output_path = save_merged_data(merged, repo_root)

        print()
        print("=" * 60)
        print("Merge Complete")
        print("=" * 60)
        print(f"Output: {output_path}")

        # Summary stats
        with_perf = sum(1 for r in merged if r.get("performance"))
        charters = sum(1 for r in merged if r.get("is_charter"))
        by_county = {}
        for r in merged:
            county = r.get("county", "Unknown")
            by_county[county] = by_county.get(county, 0) + 1

        print(f"Total schools: {len(merged)}")
        print(f"With performance grades: {with_perf}")
        print(f"Charter schools: {charters}")
        print(f"Counties covered: {len(by_county)}")

        return 0

    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
