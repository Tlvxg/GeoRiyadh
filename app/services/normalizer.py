"""Address normalization for consistent geocoding cache keys."""

import re
import unicodedata


def normalize_address(address: str) -> str:
    """Normalize an address for consistent cache key generation.

    Normalization steps:
    1. Unicode normalize (NFC form)
    2. Lowercase
    3. Remove extra whitespace
    4. Remove punctuation except commas
    5. Normalize common Arabic/English variations

    Args:
        address: Raw address string (Arabic or English)

    Returns:
        Normalized address string
    """
    if not address:
        return ""

    # Unicode normalization (NFC)
    text = unicodedata.normalize("NFC", address)

    # Lowercase
    text = text.lower()

    # Normalize whitespace (multiple spaces/tabs/newlines -> single space)
    text = re.sub(r'\s+', ' ', text)

    # Remove punctuation except comma (preserves address structure)
    text = re.sub(r'[^\w\s,\u0600-\u06FF]', '', text)

    # Strip leading/trailing whitespace
    text = text.strip()

    # Common Riyadh address normalizations
    text = _normalize_riyadh_terms(text)

    return text


def _normalize_riyadh_terms(text: str) -> str:
    """Normalize common Riyadh address terms.

    Handles:
    - 'الرياض' / 'riyadh' / 'riyad' -> consistent form
    - 'طريق' / 'road' / 'rd' -> consistent form
    - District name variations
    """
    # English variations
    text = re.sub(r'\briyadh\b', 'riyadh', text)
    text = re.sub(r'\briyad\b', 'riyadh', text)

    # Road abbreviations
    text = re.sub(r'\brd\b', 'road', text)
    text = re.sub(r'\bst\b', 'street', text)
    text = re.sub(r'\bave\b', 'avenue', text)

    # Common district abbreviations
    text = re.sub(r'\bdist\b', 'district', text)

    return text


def extract_district(address: str) -> str | None:
    """Extract district name from address if present.

    Riyadh addresses often include district (حي) names.

    Args:
        address: Normalized address string

    Returns:
        District name or None
    """
    # Common district patterns
    patterns = [
        r'حي\s+(\S+)',  # Arabic: حي followed by name
        r'(\w+)\s+district',  # English: X district
        r'al[\s-]?(\w+)',  # Al-X pattern common in Riyadh
    ]

    for pattern in patterns:
        match = re.search(pattern, address, re.IGNORECASE)
        if match:
            return match.group(1)

    return None


def is_arabic_address(address: str) -> bool:
    """Check if address contains Arabic characters.

    Args:
        address: Address string

    Returns:
        True if address contains Arabic script
    """
    # Arabic Unicode range: U+0600 to U+06FF
    return bool(re.search(r'[\u0600-\u06FF]', address))
