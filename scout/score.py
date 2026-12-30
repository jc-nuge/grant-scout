"""Checks a score written by the model before it reaches the ledger.

The model makes the judgment. This makes sure the judgment is complete, adds up,
and quotes words that are really in the listing.
"""


def _flat(text):
    return " ".join(str(text).split()).lower()


def check(score, listing, rubric):
    """Return (total, tier). Raises ValueError listing everything wrong."""
    problems = []
    dimensions = rubric["dimensions"]
    given = score.get("scores", {})
    if set(given) != set(dimensions):
        problems.append(f"Expected exactly these dimensions: {', '.join(dimensions)}.")

    source = _flat(listing["title"] + " " + listing["description"])
    for name in dimensions.keys() & given.keys():
        entry, top = given[name], dimensions[name]["max"]
        points = entry.get("points")
        if type(points) is not int or not 0 <= points <= top:
            problems.append(f"{name}: points must be a whole number from 0 to {top}.")
        if not entry.get("why"):
            problems.append(f"{name}: needs a reason.")
        quote = _flat(entry.get("quote") or "")
        if entry.get("not_stated"):
            if quote:
                problems.append(f"{name}: has a quote but is marked not stated.")
        elif len(quote.split()) < 3:
            problems.append(f"{name}: needs a quote of at least three words, or not_stated.")
        elif quote not in source:
            problems.append(f"{name}: that quote isn't in the listing.")
    if not score.get("stretch"):
        problems.append("Name the one thing most likely to hold this back.")
    if problems:
        raise ValueError("\n".join(problems))

    total = sum(entry["points"] for entry in given.values())
    tier = "draft" if total >= rubric["draft_at"] else "near miss" if total >= rubric["near_miss_at"] else "pass"
    return total, tier
