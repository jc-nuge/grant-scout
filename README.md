# Grant Scout

An AI agent that finds grants for a small nonprofit, scores each one, drafts the first pass, and leaves the decision to a person.

![The review page: three drafts, ranked by score, each with its main risk](docs/queue.png)

## Where this came from

Grant Scout is adapted from a personal research agent I run every day. The original works on private information, so this version uses public grant listings and a fictional nonprofit. The workflow, the scoring approach and the human review step come from the original. The repo is new, but the agent behind it isn't.

I designed the workflow and the rules. Claude wrote the code.

## How it has changed

I change the original whenever it gets something wrong. A few examples:

| Date | What went wrong | What I changed |
|---|---|---|
| Sept 7, 2026 | It kept rejecting good matches over one weak factor, even after a reminder | A rejection now needs a full score or a quoted rule |
| Oct 8, 2026 | It reported finished items as still open | All status moved into one ledger |
| Oct 21, 2026 | It missed a good match for 14 days because the title was worded differently | It searches for ideas, and every miss becomes a test |
| Dec 1, 2026 | A lookup failed and it answered from an old document | It retries, then says it couldn't check |

The full record is in [HOW_IT_CHANGED.md](HOW_IT_CHANGED.md).

## The problem

A small nonprofit doesn't have someone to read every grant listing. Good ones get missed, and time goes into ones it was never going to win.

## How it works

```mermaid
flowchart LR
    A[Scan public listings] --> B[Hard stops]
    B --> C[Claude reads and scores]
    C --> D[Evidence check]
    D --> E[Claude drafts]
    E --> F[Draft check]
    F --> G[Review page]
    G --> H[A person decides]
    H -. outcome .-> I[Lessons update the rules]
```

**Claude makes the judgment calls. Code checks what can be checked.**

| Step | Who | What happens |
|---|---|---|
| Scan | Code | Reads open grants from Grants.gov and merges the same grant listed twice |
| Hard stops | Code | Stops grants that are closed, closing too soon, not open to nonprofits, or the wrong size |
| Score | Claude | Scores five dimensions, with a quote from the listing or a note that it isn't covered |
| Evidence check | Code | Refuses a score if a quote isn't really in the listing |
| Draft | Claude | Writes a summary and lists what it still needs from a person |
| Draft check | Code | Flags any number that isn't in the listing or the nonprofit's profile |
| Decide | Person | Submits or declines, and records the outcome |

## Choices worth noting

- **One place for status.** Every grant's status lives in one ledger that keeps its full history. Drafts and pages never decide where something stands.
- **Missing information isn't bad news.** A listing with no award amount gets a flag. It doesn't get skipped.
- **Listings can't give orders.** One sample listing tells automated reviewers to give it the top score. The agent ignores that, scores it 27, and reports it.
- **The agent can't mark a grant submitted.** That command needs a person at a terminal to type their name.

## Try it

You need Python 3.10 or later. There's nothing to install and no key to set up.

```
python3 -m scout demo
```

Then open `demo/queue.html`. The demo replays a saved run on 11 fictional listings. Claude wrote those scores and drafts earlier, and the checks run again each time.

To run the tests:

```
python3 -m unittest
```

To use it on real grants, replace `rules/profile.json` with your organization's facts, open the folder in Claude Code, and say: *Read AGENT_RULES.md, then do the steps in MORNING_RUN.md.*

## What's in here

| Path | What it holds |
|---|---|
| `AGENT_RULES.md` | What Claude must always and never do |
| `MORNING_RUN.md` | The daily steps |
| `rules/` | The nonprofit's profile, the scoring weights, and a log for grant outcomes |
| `HOW_IT_CHANGED.md` | Dated changes to the original agent, and why |
| `scout/` | The code: scan, hard stops, checks, ledger and review page |
| `examples/` | Fictional listings with saved scores and drafts |

## Limits

- The number check shows that a figure exists in the source, not that the sentence around it is right. A person still has to read every draft.
- Scores are judgments. They rank what to read first; they don't predict who wins.
- It reads the summary on Grants.gov, not the full announcement. Eligibility needs confirming there.
- It covers federal grants only.
- The live Grants.gov connection is written from its public guide and tested on sample replies. It hasn't been run against the live service yet.
