"""Checks a draft before a person sees it."""
import json
import re

HEADINGS = ["Why it fits", "Eligibility checklist", "Draft summary", "Needs a person"]
MAX_WORDS = 450
EMPTY_PHRASES = ["cutting-edge", "leverage", "synergy", "transformative", "holistic", "game-chang", "delve"]


def _numbers(text):
    return {n.replace(",", "").lstrip("0") or "0" for n in re.findall(r"\d[\d,]*(?<!,)", text)}


def check(draft, row, profile):
    """Return a list of problems. An empty list means it passed."""
    problems = []
    if re.findall(r"^## (.+)$", draft, re.M) != HEADINGS:
        problems.append("Headings must be, in order: " + "; ".join(HEADINGS) + ".")
    words = len(draft.split())
    if words > MAX_WORDS:
        problems.append(f"{words} words; the limit is {MAX_WORDS}.")

    # A number that is in neither the listing nor the profile was made up or worked out.
    known = _numbers(json.dumps(row["listing"]) + json.dumps(profile))
    for number in sorted(_numbers(draft) - known):
        problems.append(f"The number {number} isn't in the listing or the profile.")

    for phrase in EMPTY_PHRASES:
        if phrase in draft.lower():
            problems.append(f"Empty phrase: '{phrase}'.")

    needs = draft.split("## Needs a person")[-1].lower()
    if row["listing"]["cost_share"] and "match" not in needs and "cost share" not in needs:
        problems.append("The grant requires a cost share; raise it under 'Needs a person'.")
    return problems
