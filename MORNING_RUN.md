# Morning run

Follow `AGENT_RULES.md` throughout.

1. Run `python3 -m scout scan`. If it fails, stop and report the error. Don't use old listings as if they were new.
2. Run `python3 -m scout next`. It prints every listing that still needs a score.
3. Read each listing in full. Score it against `rules/scoring.json` and `rules/profile.json`, write `data/scores/<id>.json`, then run `python3 -m scout score data/scores/<id>.json`. If the check fails, fix the score file and run it again.
4. For each listing in the `draft` tier, write `data/drafts/<id>.md` and run `python3 -m scout review data/drafts/<id>.md <id>`. Fix what it finds.
5. Run `python3 -m scout page`.
6. Finish with a short summary: what's ready, the nearest deadline, and anything you couldn't read or check.
