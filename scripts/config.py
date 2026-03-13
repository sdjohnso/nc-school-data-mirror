"""
Configuration for NC School Data Mirror

Data Sources:
- Urban Institute Education Data Portal (school directory, enrollment, demographics)
- NC DPI Report Cards (performance grades, test scores)
"""

# Urban Institute API
URBAN_INSTITUTE_API = "https://educationdata.urban.org/api/v1"
URBAN_INSTITUTE_DIRECTORY_ENDPOINT = "/schools/ccd/directory"

# NC State FIPS code
NC_FIPS = 37

# Latest available data years (update when new data releases)
DIRECTORY_YEAR = 2022  # Urban Institute CCD data
PERFORMANCE_YEAR = "2023-24"  # NC DPI Report Card year

# NC DPI Report Card data
# Note: URL pattern may change - check https://www.dpi.nc.gov/data-reports/school-report-cards
NC_DPI_REPORT_CARD_BASE = "https://www.dpi.nc.gov/media"
# This ID changes each year - need to discover programmatically or update manually
NC_DPI_REPORT_CARD_FILE_ID = None  # Will be set after discovering current URL

# NC County FIPS codes (37 = NC state, last 3 digits = county)
NC_COUNTIES = {
    "37001": "Alamance",
    "37003": "Alexander",
    "37005": "Alleghany",
    "37007": "Anson",
    "37009": "Ashe",
    "37011": "Avery",
    "37013": "Beaufort",
    "37015": "Bertie",
    "37017": "Bladen",
    "37019": "Brunswick",
    "37021": "Buncombe",
    "37023": "Burke",
    "37025": "Cabarrus",
    "37027": "Caldwell",
    "37029": "Camden",
    "37031": "Carteret",
    "37033": "Caswell",
    "37035": "Catawba",
    "37037": "Chatham",
    "37039": "Cherokee",
    "37041": "Chowan",
    "37043": "Clay",
    "37045": "Cleveland",
    "37047": "Columbus",
    "37049": "Craven",
    "37051": "Cumberland",
    "37053": "Currituck",
    "37055": "Dare",
    "37057": "Davidson",
    "37059": "Davie",
    "37061": "Duplin",
    "37063": "Durham",
    "37065": "Edgecombe",
    "37067": "Forsyth",
    "37069": "Franklin",
    "37071": "Gaston",
    "37073": "Gates",
    "37075": "Graham",
    "37077": "Granville",
    "37079": "Greene",
    "37081": "Guilford",
    "37083": "Halifax",
    "37085": "Harnett",
    "37087": "Haywood",
    "37089": "Henderson",
    "37091": "Hertford",
    "37093": "Hoke",
    "37095": "Hyde",
    "37097": "Iredell",
    "37099": "Jackson",
    "37101": "Johnston",
    "37103": "Jones",
    "37105": "Lee",
    "37107": "Lenoir",
    "37109": "Lincoln",
    "37111": "Mcdowell",
    "37113": "Macon",
    "37115": "Madison",
    "37117": "Martin",
    "37119": "Mecklenburg",
    "37121": "Mitchell",
    "37123": "Montgomery",
    "37125": "Moore",
    "37127": "Nash",
    "37129": "New Hanover",
    "37131": "Northampton",
    "37133": "Onslow",
    "37135": "Orange",
    "37137": "Pamlico",
    "37139": "Pasquotank",
    "37141": "Pender",
    "37143": "Perquimans",
    "37145": "Person",
    "37147": "Pitt",
    "37149": "Polk",
    "37151": "Randolph",
    "37153": "Richmond",
    "37155": "Robeson",
    "37157": "Rockingham",
    "37159": "Rowan",
    "37161": "Rutherford",
    "37163": "Sampson",
    "37165": "Scotland",
    "37167": "Stanly",
    "37169": "Stokes",
    "37171": "Surry",
    "37173": "Swain",
    "37175": "Transylvania",
    "37177": "Tyrrell",
    "37179": "Union",
    "37181": "Vance",
    "37183": "Wake",
    "37185": "Warren",
    "37187": "Washington",
    "37189": "Watauga",
    "37191": "Wayne",
    "37193": "Wilkes",
    "37195": "Wilson",
    "37197": "Yadkin",
    "37199": "Yancey",
}

# Reverse lookup: county name -> FIPS
COUNTY_NAME_TO_FIPS = {v.lower(): k for k, v in NC_COUNTIES.items()}

# School level codes (from NCES CCD)
SCHOOL_LEVELS = {
    1: "primary",      # Primary (low grade = PK-3, high grade = PK-8)
    2: "middle",       # Middle (low grade = 4-7, high grade = 4-9)
    3: "high",         # High (low grade = 7-12, high grade = 12)
    4: "other",        # Other (includes K-12, ungraded, etc.)
    -1: "not_applicable",
    -2: "not_available",
}

# School type codes
SCHOOL_TYPES = {
    1: "regular",
    2: "special_education",
    3: "vocational",
    4: "alternative",
    5: "reportable_program",
    -1: "not_applicable",
    -2: "not_available",
}

# Grade level mappings (NCES codes to display)
GRADE_DISPLAY = {
    -1: "PK",
    0: "K",
    1: "1", 2: "2", 3: "3", 4: "4", 5: "5", 6: "6",
    7: "7", 8: "8", 9: "9", 10: "10", 11: "11", 12: "12",
    13: "13",  # Some schools go beyond 12
    -2: "UG",  # Ungraded
}

# Fields to extract from Urban Institute API
DIRECTORY_FIELDS = [
    "ncessch",          # NCES School ID
    "school_name",      # School name
    "leaid",            # LEA (district) ID
    "lea_name",         # District name
    "street_location",
    "city_location",
    "state_location",
    "zip_location",
    "phone",
    "latitude",
    "longitude",
    "county_code",
    "school_level",
    "school_type",
    "lowest_grade_offered",
    "highest_grade_offered",
    "charter",
    "magnet",
    "enrollment",
    "teachers_fte",
    "free_or_reduced_price_lunch",
]

# Output paths (relative to repo root)
RAW_DIRECTORY_PATH = "raw/directory"
RAW_PERFORMANCE_PATH = "raw/performance"
DATA_OUTPUT_PATH = "data"
BY_COUNTY_PATH = "data/by_county"
