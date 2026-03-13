# NC School Data Mirror

## Purpose

This project provides a free, open, auto-updating mirror of North Carolina public and charter school data. The goal is **liberating information** - making school quality data easily accessible to:

- Real estate applications (like Reilize) showing school info for properties
- AI assistants answering questions about schools
- Researchers and developers who need structured school data
- Anyone who wants school information without navigating government websites

## Why This Exists

School data is public but fragmented across multiple sources:
- **Urban Institute** has directory data (names, addresses, enrollment) but no performance grades
- **NC DPI** has performance grades (A-F) but in hard-to-use Excel/ZIP formats
- Neither offers a simple API that combines both

This mirror solves that by:
1. Pulling from both sources automatically
2. Matching schools across datasets (using state school IDs)
3. Publishing clean, merged JSON files to GitHub
4. Updating monthly via GitHub Actions

## Data Sources

| Source | What It Provides | License |
|--------|------------------|---------|
| [Urban Institute Education Data Portal](https://educationdata.urban.org/) | Directory (name, address, enrollment, demographics) | ODC-By (requires attribution) |
| [NC DPI School Report Cards](https://www.dpi.nc.gov/data-reports/school-report-cards) | Performance grades (A-F), test scores, growth | Public government data |

## Key Files

| File | Purpose |
|------|---------|
| `data/schools.json` | All ~2,800 NC schools with merged data |
| `data/by_county/{county}.json` | Pre-filtered by county (100 files) |
| `data/school_name_index.json` | Fuzzy name matching lookup |
| `scripts/update_mirror.py` | Main orchestrator - runs full pipeline |
| `.github/workflows/update-mirror.yml` | Monthly automation |

## Running the Pipeline

```bash
# Full update (pulls both sources, merges, generates output)
python scripts/update_mirror.py

# Just regenerate outputs from existing raw data
python scripts/update_mirror.py --generate

# Individual steps
python scripts/pull_directory.py      # Urban Institute API
python scripts/pull_performance.py    # NC DPI ZIP download
python scripts/merge_data.py          # Combine datasets
python scripts/generate_output.py     # Create final JSON files
```

## How Matching Works

The key insight: NC DPI uses `agency_code` (e.g., "740324") which matches Urban Institute's `seasch` field with the hyphen removed (e.g., "740-324").

This gives us 99.8% match rate between the two datasets.

## Update Schedule

- **Monthly** on the 1st at 6 AM EST (via GitHub Actions)
- Data sources update **annually** (NC DPI releases spring each year)
- Monthly checks catch corrections without excessive API calls

## For Reilize Integration

Fetch directly from raw GitHub:

```javascript
// All Pitt County schools
const url = 'https://raw.githubusercontent.com/sdjohnso/nc-school-data-mirror/main/data/by_county/pitt.json';
const schools = await fetch(url).then(r => r.json());

// Find school by name
const school = schools.find(s => s.name.includes('Aycock'));
console.log(school.performance.grade); // "C"
```

## Data Schema

```json
{
  "nces_id": "370297001234",
  "name": "E B Aycock Middle",
  "city": "Greenville",
  "county": "Pitt",
  "grade_span": "6-8",
  "enrollment": 661,
  "is_charter": false,
  "performance": {
    "year": 2024,
    "grade": "C",
    "score": 52.1,
    "achievement_score": 45.3,
    "growth_score": 68.2
  }
}
```

## Future Enhancements

Documented in the completed plan at `~/Documents/Real-Estate/plans/completed/nc-school-data-mirror-plan.md`:

1. **Private School Directory** - Add NCES Private School Survey data (no grades, but enrollment/demographics)
2. **School Boundaries** - GIS attendance zone data (would need county-level sources)
3. **Historical Trends** - Year-over-year grade changes

## Attribution Required

When using this data, include attribution per the ODC-By license:

> School data from Urban Institute Education Data Portal (https://educationdata.urban.org/) and NC Department of Public Instruction (https://www.dpi.nc.gov/)
