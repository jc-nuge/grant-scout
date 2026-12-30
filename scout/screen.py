"""Hard stops: the few facts that rule a grant out without any judgment.

Unknown values never stop a grant. They are returned as flags instead.
"""
from datetime import date

ANYONE = "99"  # Grants.gov code for "Unrestricted"
OTHER = "25"   # "Others (see text)": someone has to read the listing


def screen(listing, profile, stops, today):
    """Return (reason to stop or None, list of flags)."""
    flags = []

    types = listing["applicant_types"]
    if not types or OTHER in types:
        flags.append("Eligibility needs a read: the listing doesn't settle it by code.")
    elif profile["applicant_type"] not in types and ANYONE not in types:
        return f"Not open to this type of applicant: {profile['applicant_type_label'].lower()}.", flags

    if listing["closes"]:
        days = (date.fromisoformat(listing["closes"]) - today).days
        if days < stops["min_days_to_deadline"]:
            return ("Already closed." if days < 0 else f"Closes in {days} days, too soon to prepare well."), flags
    else:
        flags.append("No deadline posted.")

    floor, ceiling = listing["award_floor"], listing["award_ceiling"]
    if floor and floor > stops["max_award_floor_usd"]:
        return f"Smallest award is ${floor:,}, more than the organization can manage.", flags
    if ceiling and ceiling < stops["min_award_ceiling_usd"]:
        return f"Largest award is ${ceiling:,}, too small for the work involved.", flags
    if not ceiling:
        flags.append("No award amount posted.")
    if listing["cost_share"]:
        flags.append("Cost share required.")
    return None, flags
