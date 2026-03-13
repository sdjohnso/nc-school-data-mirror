# NC School Data Mirror

An auto-updating mirror of North Carolina public and charter school data, combining directory information with performance grades.

## Data Sources

| Source | Data | Update Frequency |
|--------|------|------------------|
| [Urban Institute Education Data Portal](https://educationdata.urban.org/) | School directory (name, address, enrollment, demographics) | Annual |
| [NC DPI School Report Cards](https://www.dpi.nc.gov/data-reports/school-report-cards) | Performance grades (A-F), test scores, growth metrics | Annual |

## Quick Start

### Fetch All NC Schools

```bash
curl -s https://raw.githubusercontent.com/sdjohnso/nc-school-data-mirror/main/data/schools.json
```

### Fetch Pitt County Schools

```bash
curl -s https://raw.githubusercontent.com/sdjohnso/nc-school-data-mirror/main/data/by_county/pitt.json
```

### In JavaScript

```javascript
const response = await fetch('https://raw.githubusercontent.com/sdjohnso/nc-school-data-mirror/main/data/schools.json');
const schools = await response.json();

// Find schools in Greenville
const greenvilleSchools = schools.filter(s => s.city === 'Greenville');
```

## Data Schema

Each school record contains:

```json
{
  "nces_id": "370297001234",
  "name": "E B Aycock Middle",
  "district": "Pitt County Schools",
  "address": "1501 S Elm St",
  "city": "Greenville",
  "state": "NC",
  "zip": "27858",
  "county": "Pitt",
  "latitude": 35.5847,
  "longitude": -77.3664,
  "phone": "(252) 752-1131",
  "grade_span": "6-8",
  "school_level": "middle",
  "is_charter": false,
  "enrollment": 661,
  "student_teacher_ratio": 14.7,
  "free_reduced_lunch_pct": 62.3,
  "performance": {
    "year": 2024,
    "grade": "C",
    "score": 52.1,
    "achievement_score": 45.3,
    "growth_score": 68.2
  },
  "last_updated": "2026-03-12"
}
```

### Performance Grades

NC schools receive letter grades (A-F) based on:
- **80% Achievement**: Student proficiency on state tests
- **20% Growth**: Academic progress compared to peers

| Grade | Score Range |
|-------|-------------|
| A | 85-100 |
| B | 70-84 |
| C | 55-69 |
| D | 40-54 |
| F | Below 40 |

## Files

| File | Description |
|------|-------------|
| `data/schools.json` | All ~8,000 NC schools |
| `data/by_county/{county}.json` | Schools filtered by county |
| `data/school_name_index.json` | Name lookup for fuzzy matching |
| `raw/directory/` | Raw Urban Institute API responses |
| `raw/performance/` | Raw NC DPI data |

## Update Schedule

- **Monthly** on the 1st at 6 AM EST
- Manual updates via GitHub Actions workflow dispatch

Data sources update annually (NC DPI releases in spring), so monthly checks ensure we catch updates without excessive API calls.

## Running Locally

```bash
# Install dependencies
pip install pandas openpyxl

# Run full update
python scripts/update_mirror.py

# Or run individual steps
python scripts/pull_directory.py
python scripts/pull_performance.py
python scripts/merge_data.py
python scripts/generate_output.py
```

## School Name Matching

The `school_name_index.json` file helps match informal school names (e.g., from MLS listings) to NCES IDs:

```python
import json

with open('data/school_name_index.json') as f:
    index = json.load(f)

# Exact match
mls_school = "e b aycock middle"
matches = index['simple_index'].get(mls_school, [])

# Fuzzy match with county
matches = index['variant_index'].get(f"aycock|pitt", [])
```

## License

See [ATTRIBUTION.md](ATTRIBUTION.md) for data source licenses and required attribution.

## Contributing

This is an automated mirror. If you notice data issues:
- For school directory data: Contact [Urban Institute](https://educationdata.urban.org/)
- For performance data: Contact [NC DPI](mailto:reportcards@dpi.nc.gov)
