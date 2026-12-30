"""Command line: python3 -m scout <command>. Run from the repo folder."""
import argparse
import json
import shutil
import sys
from datetime import date
from pathlib import Path

from . import grants_gov, page, review, score
from .ledger import PERSON_ONLY, Ledger
from .screen import screen

ROOT = Path(__file__).resolve().parent.parent
DEMO_DAY = date(2026, 12, 30)  # the sample listings' deadlines are set around this date


def load(path):
    return json.loads(Path(path).read_text())


PROFILE = load(ROOT / "rules/profile.json")
RUBRIC = load(ROOT / "rules/scoring.json")


def scan(folder, listings, warnings, today):
    ledger = Ledger(folder / "ledger.json")
    counts = {"new": 0, "changed": 0, "duplicate": 0, "known": 0}
    for listing in listings:
        counts[ledger.add(listing, today)] += 1
    stopped = 0
    for grant_id, row in ledger.rows.items():
        if row["status"] == "found":
            reason, row["flags"] = screen(row["listing"], PROFILE, RUBRIC["hard_stops"], today)
            if reason:
                ledger.move(grant_id, "stopped", today, reason, reason=reason)
                stopped += 1
    ledger.save()
    (folder / "last_scan.json").write_text(json.dumps({"date": today.isoformat(), "warnings": warnings}, indent=2))
    print(", ".join(f"{n} {k}" for k, n in counts.items()) + f"; {stopped} stopped by hard rules.")
    for warning in warnings:
        print("WARNING:", warning)


def add_score(folder, path, today):
    entry = load(path)
    ledger = Ledger(folder / "ledger.json")
    row = ledger.get(entry["id"])
    total, tier = score.check(entry, row["listing"], RUBRIC)
    ledger.move(entry["id"], "scored", today, f"Scored {total}: {tier}.", total=total, tier=tier, draft=None,
                scores=entry["scores"], stretch=entry["stretch"], score_flags=entry.get("flags", []))
    ledger.save()
    print(f"{entry['id']}: {total}, {tier}")


def add_draft(folder, path, grant_id, today):
    ledger = Ledger(folder / "ledger.json")
    row = ledger.get(grant_id)
    if row.get("tier") != "draft":
        raise ValueError(f"{grant_id} isn't in the draft tier.")
    text = Path(path).read_text()
    problems = review.check(text, row, PROFILE)
    if problems:
        raise ValueError("\n".join(problems))
    ledger.move(grant_id, "drafted", today, "Draft passed review.", draft=text)
    ledger.save()
    print(f"{grant_id}: draft passed review")


def write_page(folder, today):
    rows = Ledger(folder / "ledger.json").rows
    out = folder / "queue.html"
    out.write_text(page.render(rows, load(folder / "last_scan.json"), PROFILE, RUBRIC, today))
    print("Wrote", out.relative_to(ROOT))


def demo():
    """Replay the saved sample run. Needs no network and no AI model."""
    folder = ROOT / "demo"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir()
    scan(folder, load(ROOT / "examples/listings.json"), [], DEMO_DAY)
    for path in sorted((ROOT / "examples/scores").glob("*.json")):
        add_score(folder, path, DEMO_DAY)
    for path in sorted((ROOT / "examples/drafts").glob("*.md")):
        add_draft(folder, path, path.stem, DEMO_DAY)
    write_page(folder, DEMO_DAY)


def decide(folder, grant_id, status, note, today):
    ledger = Ledger(folder / "ledger.json")
    title = ledger.get(grant_id)["listing"]["title"]
    if not sys.stdin.isatty():
        raise PermissionError("A person has to run this in a terminal.")
    name = input(f"Mark '{title}' as {status}. Type your name to confirm: ").strip()
    if not name:
        raise ValueError("Nothing changed.")
    ledger.move(grant_id, status, today, note, by=name)
    ledger.save()
    print("Saved.")


def main():
    parser = argparse.ArgumentParser(prog="scout", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("demo", help="replay the sample run")
    commands.add_parser("scan", help="read open grants and apply the hard stops")
    commands.add_parser("next", help="print the listings that need a score")
    commands.add_parser("score", help="check and record a score").add_argument("file")
    sub = commands.add_parser("review", help="check and record a draft")
    sub.add_argument("file")
    sub.add_argument("id")
    commands.add_parser("page", help="write the review page")
    commands.add_parser("status", help="print where every grant stands")
    sub = commands.add_parser("decide", help="record a person's decision or an outcome")
    sub.add_argument("id")
    sub.add_argument("status", choices=sorted(PERSON_ONLY))
    sub.add_argument("--note", default="")
    args = parser.parse_args()

    folder, today = ROOT / "data", date.today()
    for name in ("scores", "drafts"):
        (folder / name).mkdir(parents=True, exist_ok=True)
    try:
        if args.command == "demo":
            demo()
        elif args.command == "scan":
            scan(folder, *grants_gov.fetch(PROFILE["search_keywords"]), today)
        elif args.command == "next":
            rows = Ledger(folder / "ledger.json").rows.values()
            print(json.dumps([{**r["listing"], "flags": r["flags"]} for r in rows if r["status"] == "found"], indent=2))
        elif args.command == "score":
            add_score(folder, args.file, today)
        elif args.command == "review":
            add_draft(folder, args.file, args.id, today)
        elif args.command == "page":
            write_page(folder, today)
        elif args.command == "status":
            for grant_id, row in Ledger(folder / "ledger.json").rows.items():
                print(f"{grant_id}\t{row['status']}\t{row.get('total', '-')}\t{row['listing']['title']}")
        elif args.command == "decide":
            decide(folder, args.id, args.status, args.note, today)
    except (ValueError, OSError, RuntimeError) as error:  # PermissionError is an OSError
        sys.exit(f"Stopped: {error}")


if __name__ == "__main__":
    main()
