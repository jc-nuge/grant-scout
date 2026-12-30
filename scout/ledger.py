"""The ledger: the only place a grant's status lives.

Every change adds a history entry. Nothing in the history is edited or removed.
"""
import json
import os
from pathlib import Path

MOVES = {
    "found": {"scored", "stopped"},
    "stopped": {"found"},
    "scored": {"found", "scored", "drafted", "declined"},
    "drafted": {"drafted", "submitted", "declined"},
    "submitted": {"won", "rejected"},
    "declined": set(),
    "won": set(),
    "rejected": set(),
}
PERSON_ONLY = {"submitted", "declined", "won", "rejected"}


class Ledger:
    def __init__(self, path):
        self.path = Path(path)
        self.rows = json.loads(self.path.read_text()) if self.path.exists() else {}

    def save(self):
        """Write to a temporary file first so a crash can't leave half a ledger."""
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(json.dumps(self.rows, indent=2) + "\n")
        os.replace(temporary, self.path)

    def get(self, grant_id):
        if grant_id not in self.rows:
            raise ValueError(f"{grant_id} is not in the ledger.")
        return self.rows[grant_id]

    def _log(self, row, today, note, by="agent"):
        row["history"].append({"date": today.isoformat(), "status": row["status"], "by": by, "note": note})

    def move(self, grant_id, status, today, note, by="agent", **fields):
        row = self.get(grant_id)
        if status not in MOVES[row["status"]]:
            raise ValueError(f"{grant_id} can't go from {row['status']} to {status}.")
        if status in PERSON_ONLY and by == "agent":
            raise PermissionError(f"Only a person can mark a grant {status}.")
        row.update(fields, status=status)
        self._log(row, today, note, by)

    def add(self, listing, today):
        """Add or refresh a listing. Returns 'new', 'changed', 'duplicate' or 'known'."""
        row = self.rows.get(listing["id"])
        if row is None:
            twin = next((r for r in self.rows.values() if r["listing"]["number"] == listing["number"]), None)
            if twin:
                if listing["id"] not in twin["also_listed_as"]:
                    twin["also_listed_as"].append(listing["id"])
                    self._log(twin, today, f"Also listed as {listing['id']}; kept as one grant.")
                return "duplicate"
            row = {"listing": listing, "status": "found", "flags": [], "also_listed_as": [], "history": []}
            self.rows[listing["id"]] = row
            self._log(row, today, "Found by scan.")
            return "new"

        if row["listing"] == listing:
            return "known"
        changed = ", ".join(k for k in listing if listing[k] != row["listing"].get(k))
        row["listing"] = listing
        if row["status"] in ("stopped", "scored"):
            self.move(listing["id"], "found", today, f"Listing changed ({changed}); needs a fresh look.")
        else:
            self._log(row, today, f"Listing changed ({changed}).")
            row["flags"].append(f"Listing changed on {today.isoformat()} ({changed}). Recheck the draft.")
        return "changed"
