import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from scout import grants_gov, page, review, score
from scout.ledger import Ledger
from scout.screen import screen

ROOT = Path(__file__).resolve().parent.parent
TODAY = date(2026, 12, 30)


def load(path):
    return json.loads((ROOT / path).read_text())


PROFILE, RUBRIC = load("rules/profile.json"), load("rules/scoring.json")
LISTINGS = {l["id"]: l for l in load("examples/listings.json")}


class Screening(unittest.TestCase):
    def run_screen(self, grant_id, **changes):
        return screen({**LISTINGS[grant_id], **changes}, PROFILE, RUBRIC["hard_stops"], TODAY)

    def test_stops(self):
        self.assertIn("Smallest award", self.run_screen("S-1005")[0])
        self.assertIn("Not open", self.run_screen("S-1006")[0])
        self.assertIn("6 days", self.run_screen("S-1007")[0])
        self.assertIn("closed", self.run_screen("S-1001", closes="2026-12-01")[0])

    def test_unknowns_are_flagged_not_stopped(self):
        reason, flags = self.run_screen("S-1011")
        self.assertIsNone(reason)
        self.assertEqual(len(flags), 3)


class Scoring(unittest.TestCase):
    def setUp(self):
        self.entry = load("examples/scores/S-1001.json")

    def check(self):
        return score.check(self.entry, LISTINGS["S-1001"], RUBRIC)

    def test_good_score(self):
        self.assertEqual(self.check(), (89, "draft"))

    def test_invented_quote_is_refused(self):
        self.entry["scores"]["mission"]["quote"] = "guaranteed funding for every applicant"
        self.assertRaisesRegex(ValueError, "isn't in the listing", self.check)

    def test_missing_dimension_and_bad_points_are_refused(self):
        del self.entry["scores"]["award"]
        self.entry["scores"]["mission"]["points"] = 31
        self.assertRaisesRegex(ValueError, "(?s)Expected exactly.*0 to 30", self.check)


class Reviewing(unittest.TestCase):
    def check(self, grant_id, text):
        return review.check(text, {"listing": LISTINGS[grant_id]}, PROFILE)

    def test_samples_pass(self):
        for path in (ROOT / "examples/drafts").glob("*.md"):
            self.assertEqual(self.check(path.stem, path.read_text()), [])

    def test_invented_number_is_caught(self):
        text = (ROOT / "examples/drafts/S-1001.md").read_text().replace("1,150", "2,400")
        self.assertIn("2400", self.check("S-1001", text)[0])

    def test_match_must_be_raised(self):
        text = (ROOT / "examples/drafts/S-1004.md").read_text().replace("the cash match is", "this is")
        self.assertIn("cost share", self.check("S-1004", text)[0])


class TheLedger(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.ledger = Ledger(Path(self.temp.name) / "ledger.json")
        self.ledger.add(LISTINGS["S-1001"], TODAY)

    def test_same_grant_under_two_ids_is_one_row(self):
        self.assertEqual(self.ledger.add(LISTINGS["S-1002"], TODAY), "duplicate")
        self.ledger.add(LISTINGS["S-1002"], TODAY)
        self.assertEqual(len(self.ledger.rows), 1)
        self.assertEqual(len(self.ledger.get("S-1001")["history"]), 2)

    def test_agent_cannot_mark_submitted(self):
        self.ledger.move("S-1001", "scored", TODAY, "")
        self.ledger.move("S-1001", "drafted", TODAY, "")
        with self.assertRaises(PermissionError):
            self.ledger.move("S-1001", "submitted", TODAY, "")
        self.ledger.move("S-1001", "submitted", TODAY, "", by="Dana")
        self.assertEqual(self.ledger.get("S-1001")["history"][-1]["by"], "Dana")

    def test_steps_cannot_be_skipped(self):
        with self.assertRaises(ValueError):
            self.ledger.move("S-1001", "drafted", TODAY, "")

    def test_changed_listing_is_looked_at_again(self):
        self.ledger.move("S-1001", "stopped", TODAY, "Too soon.")
        self.assertEqual(self.ledger.add({**LISTINGS["S-1001"], "closes": "2027-04-01"}, TODAY), "changed")
        self.assertEqual(self.ledger.get("S-1001")["status"], "found")

    def test_save_and_reload(self):
        self.ledger.save()
        self.assertEqual(Ledger(self.ledger.path).rows, self.ledger.rows)


class GrantsGov(unittest.TestCase):
    """Uses replies shaped like the examples in the Grants.gov API guide."""
    HIT = {"id": "289999", "number": "TEST-1", "title": "Arts &amp; Food", "agencyName": "Test Agency",
           "openDate": "10/11/2023", "closeDate": ""}
    DETAIL = {"synopsis": {"synopsisDesc": "<p>Fresh&nbsp;food</p>", "awardCeiling": "none", "awardFloor": "8",
                           "costSharing": False, "applicantTypes": [{"id": "12", "description": ""}]}}

    def test_reads_and_reports_what_it_missed(self):
        def post(endpoint, body):
            if endpoint == "search2":
                return {"hitCount": 5, "oppHits": [self.HIT, {**self.HIT, "id": "2", "number": "TEST-2"}]}
            if body["opportunityId"] == 2:
                raise RuntimeError("timed out")
            return self.DETAIL
        listings, warnings = grants_gov.fetch(["food"], post=post, pause=0)
        self.assertEqual(len(warnings), 2)
        self.assertEqual(listings[0]["title"], "Arts & Food")
        self.assertEqual(listings[0]["description"], "Fresh food")
        self.assertEqual((listings[0]["award_floor"], listings[0]["award_ceiling"]), (8, None))
        self.assertEqual((listings[0]["posted"], listings[0]["closes"]), ("2023-10-11", None))


class ThePage(unittest.TestCase):
    def test_listing_text_cannot_inject_html(self):
        listing = {**LISTINGS["S-1005"], "title": "<script>alert(1)</script>"}
        rows = {"x": {"listing": listing, "status": "stopped", "reason": "Too large."}}
        out = page.render(rows, {"date": "2026-12-29", "warnings": []}, PROFILE, RUBRIC, TODAY)
        self.assertNotIn("<script>", out)
        self.assertIn("The last scan was December 29, 2026", out)


if __name__ == "__main__":
    unittest.main()
