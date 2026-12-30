# How it changed

I run the original agent every day and change it when it gets something wrong. These are real changes to that agent, with the dates I made them. I've left out what it researches, because that's private. The last line of each entry says where the lesson shows up in Grant Scout.

## 2026

### August 29: Don't rule something out on one factor
**What went wrong:** It rejected a strong match because of a single low number.
**What I changed:** Before rejecting anything, it had to ask whether the answer would be the same if that one number were neutral.
**In Grant Scout:** Missing information is neutral and gets a flag.

### September 7: Replace the reminder with a requirement
**What went wrong:** The August fix didn't hold. Six days later it made the same mistake, and I was the one who caught it both times. A reminder only works if the agent already suspects it's wrong.
**What I changed:** A rejection now needs either a full score or a named rule with the exact words that trigger it. Without one of those, the item is marked unread.
**In Grant Scout:** `scout/score.py` refuses an incomplete score or a quote that isn't in the listing.

### October 8: One place for status
**What went wrong:** Results were saved in one file while the daily report read another. It reported finished items as still open, three times in ten days.
**What I changed:** I moved status into a single ledger with a history for every item.
**In Grant Scout:** `scout/ledger.py`.

### October 21: Search for ideas, not exact phrases
**What went wrong:** A good match sat in plain sight for 14 days because its title used the right ideas in different words.
**What I changed:** Titles are now matched on concepts. I tested the new version on 46 real titles, and anything the search misses becomes a new test.
**In Grant Scout:** Not included yet. It uses plain keyword search and reads everything that comes back.

### November 1: Check the ledger before speaking
**What went wrong:** The ledger was right, but the agent read old notes and told me three finished items were still open.
**What I changed:** It has to check the ledger before it says where anything stands. Items go into the ledger when they're first scored, not later.
**In Grant Scout:** Rule 1 in `AGENT_RULES.md`. The scan adds every grant to the ledger as soon as it's found.

### November 16: Check the records themselves
**What went wrong:** A regular review found three records where updates had been saved in the wrong place. One item looked closed for weeks when it was still active.
**What I changed:** Every run now looks for that kind of damage before it starts.
**In Grant Scout:** Only the ledger code can change a status, and it won't allow a step to be skipped.

### November 28: A quick skip is never final
**What went wrong:** One item was marked as known from its title alone and went unread for five weeks.
**What I changed:** Only a full read counts. Anything skipped on its title gets looked at again the next time it appears.
**In Grant Scout:** Rule 2 in `AGENT_RULES.md`. A grant that was stopped or scored is reviewed again if its listing changes.

### December 1: When a lookup fails, say so
**What went wrong:** A ledger lookup failed, and the agent answered from an old document without telling me.
**What I changed:** It retries, and if it still can't check, it says that instead of guessing. I also cut the instructions down to the current rules and moved the reasons into an archive, because they had grown too long to follow reliably.
**In Grant Scout:** `MORNING_RUN.md` stops when a scan fails. The review page warns you when the last scan is old.

### December 6: Ready before I'm up
**What I changed:** The daily run moved to a schedule. It scans before 5 a.m. and has ranked, checked drafts waiting on one page. I still make every decision.
**In Grant Scout:** The same steps are in `MORNING_RUN.md`. You start the run yourself.

### December 18: The same item under two ids
**What went wrong:** It prepared work for something I had already handled, because the item had been listed twice under different ids.
**What I learned:** Matching on the id alone isn't enough.
**In Grant Scout:** The scan also matches on the grant's own number and keeps one record.

### December 20: Plan for lost connections
**What went wrong:** For five days, some sessions couldn't reach the browser the agent depends on.
**What I changed:** It checks the connection first, and it has a second way to start a run when the check fails.
**In Grant Scout:** Not needed. It reads a public data service directly.

### December 30: Grant Scout
I built this public version.
