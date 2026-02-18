"""Parse amount strings with unit suffixes (k, m) to yen."""
import re
from typing import Optional


def parse_amount(text: str) -> Optional[int]:
    """
    Parse an amount string with optional unit suffix to yen.

    Supports:
    - k/K: multiply by 1,000
    - m/M: multiply by 1,000,000
    - No suffix: treat as raw yen

    Examples:
        "10k" -> 10000
        "-5.5k" -> -5500
        "1m" -> 1000000
        "500" -> 500

    Args:
        text: Amount string (e.g., "10k", "-5.5k", "1m", "500")

    Returns:
        Amount in yen as integer, or None if invalid
    """
    if not text:
        return None

    # Strip whitespace and optional + prefix
    text = text.strip().lstrip("+")

    if not text:
        return None

    # Match pattern: optional minus, digits with optional decimal, optional k/m suffix
    pattern = r"^(-?\d+(?:\.\d+)?)([kmKM]?)$"
    match = re.match(pattern, text)

    if not match:
        return None

    amount_str, unit = match.groups()
    try:
        amount = float(amount_str)
    except ValueError:
        return None

    # Apply unit multiplier
    unit_lower = unit.lower()
    if unit_lower == "k":
        amount *= 1000
    elif unit_lower == "m":
        amount *= 1000000

    # Convert to integer (yen)
    return int(amount)
