#!/usr/bin/env python3
"""
Pull school directory data from Urban Institute Education Data Portal.

This script fetches all NC public and charter school directory information
including name, address, enrollment, grade levels, and demographics.

API Documentation: https://educationdata.urban.org/documentation/
"""

import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import HTTPError, URLError

# Add scripts directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import (
    URBAN_INSTITUTE_API,
    URBAN_INSTITUTE_DIRECTORY_ENDPOINT,
    NC_FIPS,
    DIRECTORY_YEAR,
    NC_COUNTIES,
    RAW_DIRECTORY_PATH,
)


def fetch_page(url: str, retries: int = 3, delay: float = 2.0) -> dict:
    """Fetch a single page from the API with retry logic."""
    for attempt in range(retries):
        try:
            req = Request(url, headers={"User-Agent": "nc-school-data-mirror/1.0"})
            with urlopen(req, timeout=60) as response:
                return json.loads(response.read().decode("utf-8"))
        except (HTTPError, URLError, TimeoutError) as e:
            if attempt < retries - 1:
                wait = delay * (2 ** attempt)
                print(f"  Retry {attempt + 1}/{retries} after {wait}s: {e}")
                time.sleep(wait)
            else:
                raise
    return {}


def fetch_all_nc_schools(year: int = DIRECTORY_YEAR) -> list:
    """
    Fetch all NC schools from Urban Institute API.

    Returns list of school records with directory information.
    """
    base_url = f"{URBAN_INSTITUTE_API}{URBAN_INSTITUTE_DIRECTORY_ENDPOINT}/{year}/"

    all_schools = []
    offset = 0
    per_page = 1000  # API max is 10000, but smaller is safer

    print(f"Fetching NC schools for year {year}...")

    while True:
        url = f"{base_url}?fips={NC_FIPS}&limit={per_page}&offset={offset}"
        print(f"  Fetching offset {offset}...")

        data = fetch_page(url)

        results = data.get("results", [])
        if not results:
            break

        all_schools.extend(results)

        # Check if there are more pages
        total = data.get("count", 0)
        offset += per_page

        if offset >= total:
            break

        # Be nice to the API
        time.sleep(1.0)

    print(f"  Total schools fetched: {len(all_schools)}")
    return all_schools


def enrich_school_data(schools: list) -> list:
    """
    Enrich school data with computed fields.

    Adds:
    - county_name (from FIPS code)
    - student_teacher_ratio
    - free_reduced_lunch_pct
    - grade_span (formatted string)
    - school_level_name
    """
    from config import SCHOOL_LEVELS, GRADE_DISPLAY

    enriched = []

    for school in schools:
        # Skip schools with no enrollment (closed/inactive)
        enrollment = school.get("enrollment")
        if enrollment is None or enrollment == 0:
            # Still include but flag as inactive
            school["status"] = "inactive"
        else:
            school["status"] = "active"

        # Add county name
        county_code = school.get("county_code")
        if county_code:
            school["county_name"] = NC_COUNTIES.get(str(county_code), "Unknown")
        else:
            school["county_name"] = "Unknown"

        # Calculate student-teacher ratio
        teachers = school.get("teachers_fte")
        if enrollment and teachers and teachers > 0:
            school["student_teacher_ratio"] = round(enrollment / teachers, 1)
        else:
            school["student_teacher_ratio"] = None

        # Calculate free/reduced lunch percentage
        frl = school.get("free_or_reduced_price_lunch")
        if enrollment and frl is not None and enrollment > 0:
            school["free_reduced_lunch_pct"] = round((frl / enrollment) * 100, 1)
        else:
            school["free_reduced_lunch_pct"] = None

        # Format grade span
        low = school.get("lowest_grade_offered")
        high = school.get("highest_grade_offered")
        if low is not None and high is not None:
            low_str = GRADE_DISPLAY.get(low, str(low))
            high_str = GRADE_DISPLAY.get(high, str(high))
            school["grade_span"] = f"{low_str}-{high_str}"
        else:
            school["grade_span"] = None

        # Add school level name
        level = school.get("school_level")
        school["school_level_name"] = SCHOOL_LEVELS.get(level, "unknown")

        # Convert charter flag to boolean
        school["is_charter"] = school.get("charter") == 1
        school["is_magnet"] = school.get("magnet") == 1

        enriched.append(school)

    return enriched


def save_directory_data(schools: list, output_dir: Path) -> dict:
    """
    Save directory data to JSON file.

    Returns metadata about the pull.
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / f"nc_schools_{DIRECTORY_YEAR}.json"
    metadata_file = output_dir / "last_pull.json"

    # Count statistics
    active_count = sum(1 for s in schools if s.get("status") == "active")
    charter_count = sum(1 for s in schools if s.get("is_charter"))

    # Count by county
    by_county = {}
    for school in schools:
        county = school.get("county_name", "Unknown")
        by_county[county] = by_county.get(county, 0) + 1

    # Save schools
    with open(output_file, "w") as f:
        json.dump(schools, f, indent=2)

    print(f"  Saved {len(schools)} schools to {output_file}")

    # Save metadata
    metadata = {
        "source": "Urban Institute Education Data Portal",
        "api_endpoint": f"{URBAN_INSTITUTE_API}{URBAN_INSTITUTE_DIRECTORY_ENDPOINT}/{DIRECTORY_YEAR}/",
        "data_year": DIRECTORY_YEAR,
        "last_pull_started": datetime.now(timezone.utc).isoformat(),
        "last_pull_completed": datetime.now(timezone.utc).isoformat(),
        "total_schools": len(schools),
        "active_schools": active_count,
        "charter_schools": charter_count,
        "counties_covered": len(by_county),
        "schools_by_county": dict(sorted(by_county.items())),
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
    output_dir = repo_root / RAW_DIRECTORY_PATH

    print("=" * 60)
    print("NC School Directory Pull")
    print("=" * 60)
    print(f"Source: Urban Institute Education Data Portal")
    print(f"Year: {DIRECTORY_YEAR}")
    print(f"Output: {output_dir}")
    print()

    start_time = time.time()

    try:
        # Fetch all NC schools
        schools = fetch_all_nc_schools()

        # Enrich with computed fields
        schools = enrich_school_data(schools)

        # Save to disk
        metadata = save_directory_data(schools, output_dir)

        duration = time.time() - start_time

        print()
        print("=" * 60)
        print("Pull Complete")
        print("=" * 60)
        print(f"Total schools: {metadata['total_schools']}")
        print(f"Active schools: {metadata['active_schools']}")
        print(f"Charter schools: {metadata['charter_schools']}")
        print(f"Counties: {metadata['counties_covered']}")
        print(f"Duration: {duration:.1f}s")

        return 0

    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
