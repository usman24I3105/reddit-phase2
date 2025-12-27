"""
Subreddit to California location mapping.

Maps subreddit names to California locations for location detection fallback.
"""
from typing import Optional, Dict, Set

# Subreddit name -> California location mapping
SUBREDDIT_LOCATION_MAP: Dict[str, str] = {
    # Major cities
    'losangeles': 'los angeles',
    'sanfrancisco': 'san francisco',
    'sandiego': 'san diego',
    'sanjose': 'san jose',
    'sacramento': 'sacramento',
    'fresno': 'fresno',
    'oakland': 'oakland',
    'longbeach': 'long beach',
    'bakersfield': 'bakersfield',
    'anaheim': 'anaheim',
    'santana': 'santa ana',
    'riverside': 'riverside',
    'irvine': 'irvine',
    'stockton': 'stockton',
    'fremont': 'fremont',
    'modesto': 'modesto',
    'fontana': 'fontana',
    'morenovalley': 'moreno valley',
    'glendale': 'glendale',
    'huntingtonbeach': 'huntington beach',
    'santaclarita': 'santa clarita',
    'gardenrove': 'garden grove',
    'oceanside': 'oceanside',
    'santarosa': 'santa rosa',
    'ranchocucamonga': 'rancho cucamonga',
    'ontario': 'ontario',
    'elkgrove': 'elk grove',
    'corona': 'corona',
    'lancaster': 'lancaster',
    'palmdale': 'palmdale',
    'salinas': 'salinas',
    'pomona': 'pomona',
    'hayward': 'hayward',
    'escondido': 'escondido',
    'sunnyvale': 'sunnyvale',
    'torrance': 'torrance',
    'pasadena': 'pasadena',
    'fullerton': 'fullerton',
    'orange': 'orange',
    'roseville': 'roseville',
    'thousandoaks': 'thousand oaks',
    'visalia': 'visalia',
    'simivalley': 'simi valley',
    'concord': 'concord',
    'santaclara': 'santa clara',
    'victorville': 'victorville',
    'vallejo': 'vallejo',
    'berkeley': 'berkeley',
    'elmonte': 'el monte',
    'downey': 'downey',
    'costamesa': 'costa mesa',
    'inglewood': 'inglewood',
    'carlsbad': 'carlsbad',
    'fairfield': 'fairfield',
    'ventura': 'ventura',
    'temecula': 'temecula',
    'antioch': 'antioch',
    'murrieta': 'murrieta',
    'richmond': 'richmond',
    'westcovina': 'west covina',
    'norwalk': 'norwalk',
    'dalycity': 'daly city',
    'burbank': 'burbank',
    'elcajon': 'el cajon',
    'sanmateo': 'san mateo',
    'rialto': 'rialto',
    'clovis': 'clovis',
    'compton': 'compton',
    'jurupavalley': 'jurupa valley',
    'vista': 'vista',
    'southgate': 'south gate',
    'missionviejo': 'mission viejo',
    'vacaville': 'vacaville',
    'carson': 'carson',
    'hesperia': 'hesperia',
    'santamaria': 'santa maria',
    'redding': 'redding',
    'westminster': 'westminster',
    'santamonica': 'santa monica',
    'chico': 'chico',
    'newportbeach': 'newport beach',
    'sanleandro': 'san leandro',
    'sanmarcos': 'san marcos',
    'whittier': 'whittier',
    'hawthorne': 'hawthorne',
    'citrusheights': 'citrus heights',
    'alhambra': 'alhambra',
    'tracy': 'tracy',
    'livermore': 'livermore',
    'buenapark': 'buena park',
    'menifee': 'menifee',
    'hemet': 'hemet',
    'lakewood': 'lakewood',
    'merced': 'merced',
    'chino': 'chino',
    'indio': 'indio',
    'redwoodcity': 'redwood city',
    'lakeforest': 'lake forest',
    'napa': 'napa',
    'tustin': 'tustin',
    'bellflower': 'bellflower',
    'mountainview': 'mountain view',
    'chinohills': 'chino hills',
    'baldwinpark': 'baldwin park',
    'alameda': 'alameda',
    'upland': 'upland',
    'sanramon': 'san ramon',
    'folsom': 'folsom',
    'pleasanton': 'pleasanton',
    'lynwood': 'lynwood',
    'applevalley': 'apple valley',
    'redlands': 'redlands',
    'turlock': 'turlock',
    'milpitas': 'milpitas',
    'ranchocordova': 'rancho cordova',
    'paloalto': 'palo alto',
    
    # Counties
    'orangecounty': 'orange county',
    'losangelescounty': 'los angeles county',
    'sandiegocounty': 'san diego county',
    'riversidecounty': 'riverside county',
    'sanbernardinocounty': 'san bernardino county',
    'santaclaracounty': 'santa clara county',
    'alamedacounty': 'alameda county',
    'sacramentocounty': 'sacramento county',
    'contracostacounty': 'contra costa county',
    'fresnocounty': 'fresno county',
    'kerncounty': 'kern county',
    'sanfranciscocounty': 'san francisco county',
    'venturacounty': 'ventura county',
    'sanmateocounty': 'san mateo county',
    'sanjoaquincounty': 'san joaquin county',
    'stanislauscounty': 'stanislaus county',
    'sonomacounty': 'sonoma county',
    'tularecounty': 'tulare county',
    'santabarbaracounty': 'santa barbara county',
    'solanocounty': 'solano county',
    'montereycounty': 'monterey county',
    'placercounty': 'placer county',
    'sanluisobispocounty': 'san luis obispo county',
    'santacruzcounty': 'santa cruz county',
    'marincounty': 'marin county',
    'mercedcounty': 'merced county',
    'buttecounty': 'butte county',
    'yolocounty': 'yolo county',
    'eldoradocounty': 'el dorado county',
    'shastacounty': 'shasta county',
    'imperialcounty': 'imperial county',
    'kingscounty': 'kings county',
    'maderacounty': 'madera county',
    'napacounty': 'napa county',
    'humboldtcounty': 'humboldt county',
    'nevadacounty': 'nevada county',
    
    # Regions
    'bayarea': 'bay area',
    'asklosangeles': 'los angeles',
    'asksf': 'san francisco',
    'inlandempire': 'inland empire',
    'realestate': 'california',  # Generic fallback
    'firsttimehomebuyer': 'california',  # Generic fallback
    'personalfinance': 'california',  # Generic fallback
    'realestateinvesting': 'california',  # Generic fallback
    'homeowners': 'california',  # Generic fallback
}

# Set of all California locations for quick lookup
CALIFORNIA_LOCATIONS: Set[str] = set(SUBREDDIT_LOCATION_MAP.values())


def normalize_subreddit_name(subreddit: str) -> str:
    """
    Normalize subreddit name for lookup.
    Removes 'r/' prefix and converts to lowercase.
    
    Args:
        subreddit: Subreddit name (e.g., "r/Sacramento" or "Sacramento")
    
    Returns:
        Normalized subreddit name (e.g., "sacramento")
    """
    if not subreddit:
        return ''
    
    # Remove 'r/' prefix if present
    normalized = subreddit.lower().strip()
    if normalized.startswith('r/'):
        normalized = normalized[2:]
    
    # Remove any remaining slashes
    normalized = normalized.replace('/', '').strip()
    
    return normalized


def get_location_from_subreddit(subreddit: str) -> Optional[str]:
    """
    Get California location from subreddit name.
    
    Args:
        subreddit: Subreddit name (e.g., "r/Sacramento" or "Sacramento")
    
    Returns:
        California location string or None if not found
    """
    normalized = normalize_subreddit_name(subreddit)
    return SUBREDDIT_LOCATION_MAP.get(normalized)


def is_california_subreddit(subreddit: str) -> bool:
    """
    Check if subreddit maps to a California location.
    
    Args:
        subreddit: Subreddit name
    
    Returns:
        True if subreddit maps to California location
    """
    return get_location_from_subreddit(subreddit) is not None


def get_all_california_locations() -> Set[str]:
    """
    Get all California locations from subreddit mapping.
    
    Returns:
        Set of all California location strings
    """
    return CALIFORNIA_LOCATIONS.copy()


