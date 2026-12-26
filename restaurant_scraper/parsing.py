"""Pure helpers shared by the spider and the pipeline (no database, no network)."""
import re

_LISTING_RE = re.compile(r"-d(\d+)-")
# "1,234" (English), "1.234" (Italian) and "1 234" with a non-breaking space.
_COUNT_RE = re.compile(r"\d{1,3}(?:[.,\u00a0\u202f]\d{3})+(?!\d)|\d+")


def listing_id(url):
    """TripAdvisor listing id ("...-d12345-Reviews-...") or None."""
    match = _LISTING_RE.search(url or "")
    return match[1] if match else None


def parse_review_count(text):
    """First count in the text, whatever thousands separator the page uses."""
    match = _COUNT_RE.search(text or "")
    return int(re.sub(r"\D", "", match[0])) if match else None


def update_present(record, item, fields):
    """Copy only the values that were actually scraped.

    A page that loads partially yields None or empty strings: those must not
    overwrite data already stored.
    """
    for field in fields:
        value = item.get(field)
        if isinstance(value, str):
            value = value.strip()
        if value is not None and value != "":
            setattr(record, field, value)
