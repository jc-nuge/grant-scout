"""Reads open grants from the public Grants.gov API. No key or login needed."""
import html
import json
import re
import time
import urllib.request
from datetime import datetime

BASE = "https://api.grants.gov/v1/api/"
ROWS = 100


def _post(endpoint, body):
    request = urllib.request.Request(
        BASE + endpoint,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "User-Agent": "grant-scout"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        reply = json.load(response)
    if reply.get("errorcode") != 0:
        raise RuntimeError(f"Grants.gov {endpoint} error: {reply.get('msg')}")
    return reply["data"]


def _date(text):
    """'10/11/2023' -> '2023-10-11'. Blank stays unknown."""
    return datetime.strptime(text, "%m/%d/%Y").date().isoformat() if text else None


def _money(value):
    """'250000' -> 250000. Blank, 'none' and 0 all mean the amount wasn't given."""
    digits = re.sub(r"[^\d.]", "", str(value or ""))
    return int(float(digits)) or None if digits.strip(".") else None


def _text(markup):
    text = html.unescape(re.sub(r"<[^>]+>", " ", markup or ""))
    return re.sub(r"\s+", " ", text).strip()


def to_listing(hit, detail):
    """Combine a search result and its detail record into one plain listing."""
    synopsis = detail.get("synopsis") or {}
    return {
        "id": str(hit["id"]),
        "number": hit["number"],
        "title": html.unescape(hit["title"]),
        "agency": html.unescape(hit.get("agencyName") or hit.get("agencyCode") or ""),
        "posted": _date(hit.get("openDate")),
        "closes": _date(hit.get("closeDate")),
        "award_floor": _money(synopsis.get("awardFloor")),
        "award_ceiling": _money(synopsis.get("awardCeiling")),
        "cost_share": synopsis.get("costSharing"),
        "applicant_types": [t["id"] for t in synopsis.get("applicantTypes") or []],
        "description": _text(synopsis.get("synopsisDesc")),
        "url": f"https://www.grants.gov/search-results-detail/{hit['id']}",
    }


def fetch(keywords, post=_post, pause=0.3):
    """Return (listings, warnings) for every open grant matching the keywords."""
    hits, warnings = {}, []
    for keyword in keywords:
        data = post("search2", {"keyword": keyword, "oppStatuses": "posted", "rows": ROWS})
        if data["hitCount"] > len(data["oppHits"]):
            warnings.append(f"'{keyword}' matched {data['hitCount']} grants; only {len(data['oppHits'])} were read.")
        for hit in data["oppHits"]:
            hits[str(hit["id"])] = hit
        time.sleep(pause)

    listings = []
    for hit in hits.values():
        try:
            detail = post("fetchOpportunity", {"opportunityId": int(hit["id"])})
            listings.append(to_listing(hit, detail))
        except Exception as error:  # one bad record shouldn't hide the rest
            warnings.append(f"Couldn't read {hit['number']}: {error}")
        time.sleep(pause)
    return listings, warnings
