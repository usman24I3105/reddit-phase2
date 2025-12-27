"""
Seed keywords into the database from the provided keyword files.

This script extracts:
- ACTION keywords: Intent words from templates
- ENTITY keywords: Real estate object words
- LOCATION keywords: California places from places file

Usage:
    python -m src.keywords.seed_keywords
    python -m src.keywords.seed_keywords --dry-run
    python -m src.keywords.seed_keywords --places-file ../keywords/places_california_complete_v2.txt
"""
import os
import re
import sys
from pathlib import Path
from typing import List, Set, Tuple

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

# Setup Django/SQLAlchemy
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')

from src.db.session import SessionLocal
from src.db.keyword_models import KeywordV2, KeywordCategory
from src.keywords.keyword_repository_v2 import KeywordRepositoryV2
from src.keywords.text_normalizer import normalize_keyword


# ─────────────────────────────────────────────────────────────────────────────
# ACTION KEYWORDS: Intent/action words
# ─────────────────────────────────────────────────────────────────────────────

ACTION_KEYWORDS = [
    # Core moving/relocation (from templates section A)
    "moving to",
    "move to", 
    "moving into",
    "relocating to",
    "relocate to",
    "planning to move",
    "considering moving",
    "thinking of moving",
    "should i move",
    "is moving worth it",
    "anyone moved",
    "tips for moving",
    "moving advice",
    "moving checklist",
    "pros and cons",
    "moving from out of state",
    "moving from another state",
    "best place to move",
    
    # Living/lifestyle (from templates section B)
    "living in",
    "anyone living",
    "what is it like living",
    "good place to live",
    "good area to live",
    "quality of life",
    "cost of living",
    "how expensive",
    "can i afford to live",
    "life in",
    "daily life",
    "things to know before moving",
    "what do you wish you knew",
    "good for newcomers",
    
    # Life stage (from templates section C)
    "moving with family",
    "moving with kids",
    "moving as a couple",
    "moving single",
    "moving with roommates",
    "moving with pets",
    "moving with a dog",
    "moving for school",
    "moving for college",
    "moving for internship",
    "moving for work",
    "job relocation",
    "with a job offer",
    "remote work living",
    "retiring in",
    "moving on a budget",
    "with limited savings",
    "as a newcomer",
    "as an immigrant",
    "on visa",
    "as an international",
    
    # Renting (from templates section D)
    "renting in",
    "apartments in",
    "best areas to rent",
    "rent prices",
    "average rent",
    "rent vs buy",
    "should i rent or buy",
    "lease terms",
    "security deposit",
    "tenant rights",
    "landlord issues",
    "rent control",
    "roommates in",
    
    # Buying (from templates section E - HIGH INTENT)
    "buy a house",
    "buying a house",
    "buy home",
    "buy property",
    "house for sale",
    "homes for sale",
    "condos for sale",
    "townhomes in",
    "new construction",
    "first time home buyer",
    "first-time homebuyer",
    "is it worth buying",
    "best time to buy",
    "is now a good time to buy",
    "real estate in",
    "housing market",
    "home prices",
    "median home price",
    "market forecast",
    "market cooling",
    "market crash",
    "overpriced homes",
    "bidding war",
    
    # Financing (from templates section F)
    "mortgage in",
    "mortgage rates",
    "best mortgage lender",
    "local lenders",
    "credit unions",
    "preapproval",
    "pre-approval",
    "how much house can i afford",
    "down payment",
    "closing costs",
    "fha loan",
    "va loan",
    "conventional loan",
    "jumbo loan",
    "points and rates",
    "rate buy down",
    "escrow in",
    "property tax",
    "property taxes",
    "mello roos",
    "hoa fees",
    "home insurance",
    "hazard insurance",
    
    # Transaction (from templates section G)
    "making an offer",
    "offer strategy",
    "how to win a bidding war",
    "contingencies",
    "inspection contingency",
    "appraisal contingency",
    "home inspection",
    "what to look for buying",
    "red flags buying",
    "seller disclosures",
    "escrow timeline",
    "appraisal issues",
    "underwriting delays",
    "closing timeline",
    "cash offer",
    "rent back",
    "earnest money deposit",
    
    # Neighborhoods (from templates section H)
    "best neighborhoods",
    "best neighborhood",
    "safe neighborhoods",
    "affordable neighborhoods",
    "family friendly neighborhoods",
    "quiet neighborhoods",
    "walkable neighborhoods",
    "best area to live",
    "where should i live",
    "which area is best",
    "best area to buy a house",
    "best area to buy a home",
    "up and coming neighborhoods",
    "bad neighborhoods",
    "areas to avoid",
    "crime in",
    "safety in",
    
    # Schools (from templates section I)
    "schools in",
    "best schools",
    "school districts",
    "good school district",
    "public schools",
    "private schools",
    "childcare in",
    "daycare in",
    "family life",
    
    # Commute (from templates section J)
    "commute from",
    "commuting in",
    "traffic in",
    "public transit",
    "parking in",
    "walkability",
    "bike friendly",
    "working in",
    "best commute neighborhoods",
    "internet providers",
    "utilities cost",
    
    # Risks (from templates section K)
    "wildfire risk",
    "fire insurance",
    "earthquake risk",
    "earthquake insurance",
    "flood risk",
    "flood insurance",
    "heat waves",
    "air quality",
    "water restrictions",
    "power outages",
    
    # Laws/taxes (from templates section L)
    "property tax rate",
    "supplemental property tax",
    "transfer tax",
    "short term rental rules",
    "zoning in",
    "building permits",
    "adu rules",
    "adding an adu",
    "renting out a room",
    
    # Reddit-specific (from templates section M)
    "any advice for",
    "any recommendations",
    "help me decide",
    "worth it",
    "anyone have experience",
    "what would you do",
    "honest opinions",
    "reality check",
    
    # Comparisons (from templates section N)
    "vs bay area",
    "vs los angeles",
    "vs san diego",
    "vs orange county",
    "moving from texas",
    "moving from florida",
    "moving from new york",
    "moving from washington",
    "moving from arizona",
    
    # Doubts (from templates section O)
    "regret moving",
    "thinking about leaving",
    "why is it so expensive",
    "is it overrated",
    "is it really that bad",
    "downsides of",
    "problems with living",
    "is it getting worse",
    "should i avoid",
]

# ─────────────────────────────────────────────────────────────────────────────
# ENTITY KEYWORDS: Real estate objects and terms
# ─────────────────────────────────────────────────────────────────────────────

ENTITY_KEYWORDS = [
    # Housing types
    "house",
    "home",
    "apartment",
    "apt",
    "condo",
    "condominium",
    "townhouse",
    "townhome",
    "duplex",
    "triplex",
    "fourplex",
    "property",
    "unit",
    "studio",
    "loft",
    "flat",
    "residence",
    "dwelling",
    
    # Housing categories
    "single family",
    "single-family",
    "multi family",
    "multi-family",
    "sfh",
    "mfh",
    "rental",
    "rentals",
    
    # Construction types
    "new construction",
    "new build",
    "new home",
    "fixer upper",
    "fixer-upper",
    "starter home",
    "move-in ready",
    
    # Real estate terms
    "real estate",
    "housing",
    "housing market",
    "listing",
    "listings",
    "for sale",
    "for rent",
    
    # Features/rooms
    "bedroom",
    "bed",
    "bathroom",
    "bath",
    "sqft",
    "square feet",
    "square foot",
    "garage",
    "backyard",
    "yard",
    "pool",
    "kitchen",
    "living room",
    
    # Financial/legal
    "hoa",
    "homeowners association",
    "mortgage",
    "down payment",
    "closing costs",
    "escrow",
    "title",
    "deed",
    
    # Investment
    "investment property",
    "rental property",
    "income property",
    "airbnb",
    "adu",
    "accessory dwelling unit",
    "granny flat",
    "in-law suite",
]


def load_locations_from_file(file_path: str) -> List[str]:
    """
    Load location keywords from places_california_complete_v2.txt
    
    Args:
        file_path: Path to places file
    
    Returns:
        List of location strings
    """
    locations = []
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        skip_patterns = [
            r'^\s*#',           # Comments
            r'^PLACES',         # Header
            r'^Notes:',         # Notes
            r'^[-─=]+',         # Separators
            r'^\s*$',           # Empty lines
        ]
        
        for line in lines:
            line = line.strip()
            
            # Skip special lines
            skip = False
            for pattern in skip_patterns:
                if re.match(pattern, line, re.IGNORECASE):
                    skip = True
                    break
            
            if skip or not line:
                continue
            
            locations.append(line)
        
        # Remove duplicates while preserving order
        seen = set()
        unique_locations = []
        for loc in locations:
            loc_lower = loc.lower()
            if loc_lower not in seen:
                seen.add(loc_lower)
                unique_locations.append(loc)
        
        return unique_locations
        
    except Exception as e:
        print(f"Error loading locations from {file_path}: {e}")
        return []


def get_default_locations() -> List[str]:
    """
    Get default California locations if file not available.
    """
    return [
        # Major cities
        "Los Angeles", "San Francisco", "San Diego", "San Jose",
        "Sacramento", "Fresno", "Oakland", "Long Beach",
        "Bakersfield", "Anaheim", "Santa Ana", "Riverside",
        "Irvine", "Stockton", "Fremont", "Modesto",
        "Fontana", "Moreno Valley", "Glendale", "Huntington Beach",
        "Santa Clarita", "Garden Grove", "Oceanside", "Santa Rosa",
        "Rancho Cucamonga", "Ontario", "Elk Grove", "Corona",
        "Lancaster", "Palmdale", "Salinas", "Pomona",
        "Hayward", "Escondido", "Sunnyvale", "Torrance",
        "Pasadena", "Fullerton", "Orange", "Roseville",
        "Thousand Oaks", "Visalia", "Simi Valley", "Concord",
        "Santa Clara", "Victorville", "Vallejo", "Berkeley",
        "El Monte", "Downey", "Costa Mesa", "Inglewood",
        "Carlsbad", "Fairfield", "Ventura", "Temecula",
        "Antioch", "Murrieta", "Richmond", "West Covina",
        "Norwalk", "Daly City", "Burbank", "El Cajon",
        "San Mateo", "Rialto", "Clovis", "Compton",
        "Jurupa Valley", "Vista", "South Gate", "Mission Viejo",
        "Vacaville", "Carson", "Hesperia", "Santa Maria",
        "Redding", "Westminster", "Santa Monica", "Chico",
        "Newport Beach", "San Leandro", "San Marcos", "Whittier",
        "Hawthorne", "Citrus Heights", "Alhambra", "Tracy",
        "Livermore", "Buena Park", "Menifee", "Hemet",
        "Lakewood", "Merced", "Chino", "Indio",
        "Redwood City", "Lake Forest", "Napa", "Tustin",
        "Bellflower", "Mountain View", "Chino Hills", "Baldwin Park",
        "Alameda", "Upland", "San Ramon", "Folsom",
        "Pleasanton", "Lynwood", "Apple Valley", "Redlands",
        "Turlock", "Milpitas", "Rancho Cordova", "Palo Alto",
        
        # Counties (with and without "County")
        "Los Angeles County", "San Diego County", "Orange County",
        "Riverside County", "San Bernardino County", "Santa Clara County",
        "Alameda County", "Sacramento County", "Contra Costa County",
        "Fresno County", "Kern County", "San Francisco County",
        "Ventura County", "San Mateo County", "San Joaquin County",
        "Stanislaus County", "Sonoma County", "Tulare County",
        "Santa Barbara County", "Solano County", "Monterey County",
        "Placer County", "San Luis Obispo County", "Santa Cruz County",
        "Marin County", "Merced County", "Butte County",
        "Yolo County", "El Dorado County", "Shasta County",
        "Imperial County", "Kings County", "Madera County",
        "Napa County", "Humboldt County", "Nevada County",
        
        # Regions/slang
        "Bay Area", "Silicon Valley", "SoCal", "NorCal",
        "Inland Empire", "Central Valley", "South Bay", "East Bay",
        "North Bay", "San Fernando Valley", "Coachella Valley",
        "Wine Country", "Central Coast", "LA Westside",
        "The Valley", "The Bay", "Peninsula",
        
        # Common abbreviations
        "LA", "SF", "SD", "SJ", "OC", "IE",
        "California", "CA", "Cali",
        
        # Popular neighborhoods
        "Hollywood", "Beverly Hills", "Santa Monica", "Venice",
        "Pasadena", "Malibu", "Burbank", "Glendale",
        "DTLA", "Downtown LA", "Downtown SF", "Westside",
        "Silver Lake", "Echo Park", "Los Feliz", "Highland Park",
        "Koreatown", "K-Town", "West Hollywood", "WeHo",
        "Mission District", "The Mission", "Castro", "SOMA",
        "Noe Valley", "Pacific Heights", "Marina", "FiDi",
        "North Beach", "Haight", "Hayes Valley", "Russian Hill",
        "Nob Hill", "Sunset District", "Richmond District",
        "La Jolla", "Pacific Beach", "PB", "Ocean Beach", "OB",
        "Hillcrest", "North Park", "Gaslamp", "Little Italy",
        "Mission Beach", "Mission Valley",
    ]


def seed_keywords(
    db_session,
    places_file: str = None,
    dry_run: bool = False,
    client_id: str = 'default'
) -> dict:
    """
    Seed keywords into the database.
    
    Args:
        db_session: SQLAlchemy session
        places_file: Optional path to places file
        dry_run: If True, don't actually write to database
        client_id: Client identifier
    
    Returns:
        Dictionary with counts of seeded keywords
    """
    repo = KeywordRepositoryV2(db_session)
    
    # Prepare keywords
    action_tuples = [(kw, KeywordCategory.ACTION) for kw in ACTION_KEYWORDS]
    entity_tuples = [(kw, KeywordCategory.ENTITY) for kw in ENTITY_KEYWORDS]
    
    # Load locations
    if places_file and os.path.exists(places_file):
        locations = load_locations_from_file(places_file)
        print(f"Loaded {len(locations)} locations from {places_file}")
    else:
        locations = get_default_locations()
        print(f"Using {len(locations)} default locations")
    
    location_tuples = [(loc, KeywordCategory.LOCATION) for loc in locations]
    
    # All keywords
    all_keywords = action_tuples + entity_tuples + location_tuples
    
    print(f"\nKeyword counts:")
    print(f"  ACTION:   {len(action_tuples)}")
    print(f"  ENTITY:   {len(entity_tuples)}")
    print(f"  LOCATION: {len(location_tuples)}")
    print(f"  TOTAL:    {len(all_keywords)}")
    
    if dry_run:
        print("\n[DRY RUN] Would create keywords but not writing to database")
        return {
            'action': len(action_tuples),
            'entity': len(entity_tuples),
            'location': len(location_tuples),
            'total': len(all_keywords)
        }
    
    # Create keywords in bulk
    print("\nSeeding keywords to database...")
    created = repo.create_keywords_bulk(all_keywords, client_id=client_id)
    
    # Get final counts
    counts = repo.get_keyword_counts(client_id=client_id)
    
    print(f"\nDatabase keyword counts:")
    print(f"  ACTION:   {counts.get('action', 0)}")
    print(f"  ENTITY:   {counts.get('entity', 0)}")
    print(f"  LOCATION: {counts.get('location', 0)}")
    print(f"  TOTAL:    {counts.get('total', 0)}")
    print(f"\nCreated {created} new keywords")
    
    return counts


def main():
    """Main entry point for CLI."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Seed keywords into database")
    parser.add_argument(
        '--places-file', 
        default='../keywords/places_california_complete_v2.txt',
        help='Path to places file'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Show what would be done without writing to database'
    )
    parser.add_argument(
        '--client-id',
        default='default',
        help='Client identifier'
    )
    
    args = parser.parse_args()
    
    # Resolve places file path
    places_file = args.places_file
    if not os.path.isabs(places_file):
        # Relative to script location
        script_dir = Path(__file__).parent
        places_file = str(script_dir / places_file)
    
    # Try alternate path if not found
    if not os.path.exists(places_file):
        alt_path = Path(__file__).parent.parent.parent.parent / 'keywords' / 'places_california_complete_v2.txt'
        if alt_path.exists():
            places_file = str(alt_path)
    
    print(f"Places file: {places_file}")
    print(f"File exists: {os.path.exists(places_file)}")
    
    # Create database tables if needed
    from src.db.session import engine
    from src.db.keyword_models import Base
    Base.metadata.create_all(bind=engine)
    
    # Seed keywords
    db = SessionLocal()
    try:
        seed_keywords(
            db_session=db,
            places_file=places_file,
            dry_run=args.dry_run,
            client_id=args.client_id
        )
    finally:
        db.close()


if __name__ == '__main__':
    main()


