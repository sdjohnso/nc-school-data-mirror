#!/usr/bin/env python3
"""
Generate final output files for consumption.

Creates:
- data/schools.json - All NC schools with directory + performance data
- data/by_county/{county}.json - Filtered by county
- data/school_name_index.json - Name lookup for MLS matching
"""

import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

# Add scripts directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import DATA_OUTPUT_PATH, BY_COUNTY_PATH, NC_COUNTIES


def load_merged_data(repo_root: Path) -> list:
    """Load the merged school data."""
    merged_file = repo_root / DATA_OUTPUT_PATH / "merged_schools.json"

    if not merged_file.exists():
        raise FileNotFoundError(f"Merged data not found: {merged_file}")

    with open(merged_file) as f:
        return json.load(f)


def normalize_name(name: str) -> str:
    """
    Normalize a school name for matching.

    - Lowercase
    - Remove punctuation
    - Collapse whitespace
    - Remove common suffixes like "Elementary", "Middle", "High"
    """
    if not name:
        return ""

    # Lowercase
    name = name.lower()

    # Remove punctuation
    name = re.sub(r"[^\w\s]", "", name)

    # Collapse whitespace
    name = " ".join(name.split())

    return name


def generate_name_variants(name: str) -> list:
    """
    Generate name variants for fuzzy matching.

    Example: "E B Aycock Middle" -> ["e b aycock middle", "eb aycock middle", "aycock middle", "aycock"]
    """
    variants = set()

    # Original normalized
    normalized = normalize_name(name)
    variants.add(normalized)

    # Remove common suffixes
    for suffix in ["elementary school", "middle school", "high school",
                   "elementary", "middle", "high", "school", "academy",
                   "magnet", "charter"]:
        if normalized.endswith(suffix):
            shortened = normalized[:-len(suffix)].strip()
            if shortened:
                variants.add(shortened)

    # Remove single-letter words (initials like "E B")
    no_initials = " ".join(w for w in normalized.split() if len(w) > 1)
    if no_initials and no_initials != normalized:
        variants.add(no_initials)

    # Just the first significant word (for cases like "Aycock" matching "E B Aycock Middle")
    words = [w for w in normalized.split() if len(w) > 2]
    if words:
        # Skip common words
        for word in words:
            if word not in ["the", "and", "school", "elementary", "middle", "high", "academy"]:
                variants.add(word)
                break

    return list(variants)


def create_school_record(school: dict) -> dict:
    """
    Create the final school record for output.

    This is the schema that consumers will use.
    """
    record = {
        # Identifiers
        "nces_id": school.get("nces_id"),
        "agency_code": school.get("agency_code"),

        # Basic info
        "name": school.get("name"),
        "district": school.get("district"),

        # Location
        "address": school.get("address"),
        "city": school.get("city"),
        "state": school.get("state", "NC"),
        "zip": school.get("zip"),
        "county": school.get("county"),
        "latitude": school.get("latitude"),
        "longitude": school.get("longitude"),
        "phone": school.get("phone"),

        # Characteristics
        "grade_span": school.get("grade_span"),
        "school_level": school.get("school_level"),
        "is_charter": school.get("is_charter", False),
        "is_magnet": school.get("is_magnet", False),

        # Enrollment
        "enrollment": school.get("enrollment"),
        "student_teacher_ratio": school.get("student_teacher_ratio"),
        "free_reduced_lunch_pct": school.get("free_reduced_lunch_pct"),

        # Performance (may be null)
        "performance": school.get("performance"),

        # Metadata
        "last_updated": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    }

    return record


def generate_schools_json(schools: list, repo_root: Path) -> str:
    """Generate the main schools.json file."""
    output_dir = repo_root / DATA_OUTPUT_PATH
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / "schools.json"

    # Create final records
    records = [create_school_record(s) for s in schools]

    # Sort by name for consistency
    records.sort(key=lambda x: (x.get("county", ""), x.get("name", "")))

    with open(output_file, "w") as f:
        json.dump(records, f, indent=2)

    print(f"Generated {output_file.name}: {len(records)} schools")
    return str(output_file)


def generate_by_county(schools: list, repo_root: Path) -> int:
    """Generate per-county JSON files."""
    output_dir = repo_root / BY_COUNTY_PATH
    output_dir.mkdir(parents=True, exist_ok=True)

    # Group by county
    by_county = {}
    for school in schools:
        county = school.get("county", "Unknown")
        if county not in by_county:
            by_county[county] = []
        by_county[county].append(create_school_record(school))

    # Write each county file
    count = 0
    for county, county_schools in by_county.items():
        # Sanitize filename
        filename = county.lower().replace(" ", "_").replace("'", "") + ".json"
        filepath = output_dir / filename

        # Sort by name
        county_schools.sort(key=lambda x: x.get("name", ""))

        with open(filepath, "w") as f:
            json.dump(county_schools, f, indent=2)

        count += 1

    print(f"Generated {count} county files in {BY_COUNTY_PATH}/")
    return count


def generate_name_index(schools: list, repo_root: Path) -> str:
    """
    Generate school name index for fuzzy matching.

    Maps normalized name variants to NCES IDs.
    """
    output_dir = repo_root / DATA_OUTPUT_PATH
    output_file = output_dir / "school_name_index.json"

    index = {}

    for school in schools:
        name = school.get("name")
        nces_id = school.get("nces_id")
        county = school.get("county", "")

        if not name or not nces_id:
            continue

        # Generate variants
        variants = generate_name_variants(name)

        for variant in variants:
            # Key includes county for disambiguation
            # "aycock" could exist in multiple counties
            key = f"{variant}|{county.lower()}"

            if key not in index:
                index[key] = []

            # Store just the NCES ID
            if nces_id not in index[key]:
                index[key].append(nces_id)

    # Also create a simple name -> id mapping (may have duplicates)
    simple_index = {}
    for school in schools:
        name = school.get("name")
        nces_id = school.get("nces_id")
        if name and nces_id:
            normalized = normalize_name(name)
            if normalized not in simple_index:
                simple_index[normalized] = []
            if nces_id not in simple_index[normalized]:
                simple_index[normalized].append(nces_id)

    output_data = {
        "description": "School name index for matching MLS school names to NCES IDs",
        "usage": "Normalize the school name, lookup in simple_index or variant_index with county",
        "generated": datetime.now(timezone.utc).isoformat(),
        "simple_index": simple_index,
        "variant_index": index,
    }

    with open(output_file, "w") as f:
        json.dump(output_data, f, indent=2)

    print(f"Generated {output_file.name}: {len(simple_index)} simple entries, {len(index)} variant entries")
    return str(output_file)


def generate_metadata(schools: list, repo_root: Path) -> str:
    """Generate LAST_UPDATED.md dashboard."""
    output_file = repo_root / "LAST_UPDATED.md"

    # Collect stats
    total = len(schools)
    with_perf = sum(1 for s in schools if s.get("performance"))
    charters = sum(1 for s in schools if s.get("is_charter"))
    active = sum(1 for s in schools if s.get("status") == "active")

    # Grade distribution
    grades = {}
    for s in schools:
        perf = s.get("performance")
        if perf:
            grade = perf.get("grade", "Unknown")
            grades[grade] = grades.get(grade, 0) + 1

    # By county
    by_county = {}
    for s in schools:
        county = s.get("county", "Unknown")
        by_county[county] = by_county.get(county, 0) + 1

    # Find Pitt County specifically
    pitt_count = by_county.get("Pitt", 0)

    now = datetime.now(timezone.utc)

    content = f"""# NC School Data Mirror - Last Updated

**Last sync:** {now.strftime("%Y-%m-%d %H:%M:%S UTC")}

## Summary

| Metric | Count |
|--------|-------|
| Total Schools | {total:,} |
| Active Schools | {active:,} |
| Charter Schools | {charters:,} |
| With Performance Grades | {with_perf:,} |
| Counties Covered | {len(by_county)} |

## Performance Grade Distribution

| Grade | Count |
|-------|-------|
"""

    for grade in ["A", "B", "C", "D", "F", "No Grade"]:
        count = grades.get(grade, 0)
        if count > 0:
            content += f"| {grade} | {count:,} |\n"

    content += f"""
## Selected Counties

| County | Schools |
|--------|---------|
| Pitt | {pitt_count} |
| Wake | {by_county.get('Wake', 0)} |
| Mecklenburg | {by_county.get('Mecklenburg', 0)} |
| Guilford | {by_county.get('Guilford', 0)} |
| Cumberland | {by_county.get('Cumberland', 0)} |

## Data Sources

- **School Directory:** [Urban Institute Education Data Portal](https://educationdata.urban.org/)
- **Performance Grades:** [NC DPI School Report Cards](https://www.dpi.nc.gov/data-reports/school-report-cards)

## Files

- `data/schools.json` - All {total:,} NC schools
- `data/by_county/pitt.json` - Pitt County schools
- `data/school_name_index.json` - Name lookup for matching

---

*This data is updated monthly. See [ATTRIBUTION.md](ATTRIBUTION.md) for license information.*
"""

    with open(output_file, "w") as f:
        f.write(content)

    print(f"Generated {output_file.name}")
    return str(output_file)


def main():
    """Main entry point."""
    script_dir = Path(__file__).parent
    repo_root = script_dir.parent

    print("=" * 60)
    print("Generate Output Files")
    print("=" * 60)
    print()

    try:
        # Load merged data
        print("Loading merged data...")
        schools = load_merged_data(repo_root)
        print(f"  Loaded {len(schools)} schools")
        print()

        # Generate outputs
        generate_schools_json(schools, repo_root)
        generate_by_county(schools, repo_root)
        generate_name_index(schools, repo_root)
        generate_metadata(schools, repo_root)

        print()
        print("=" * 60)
        print("Output Generation Complete")
        print("=" * 60)

        return 0

    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
