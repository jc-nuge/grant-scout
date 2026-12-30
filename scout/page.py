"""Builds the review page: one self-contained HTML file."""
import re
from datetime import date
from html import escape

STYLE = """
:root{--ink:#1d2a26;--soft:#5c6b65;--line:#d9e0dc;--bg:#f5f7f5;--card:#fff;--go:#1f6b4f;--warn:#8a4b08;--warnbg:#fdf1e1}
@media(prefers-color-scheme:dark){:root{--ink:#e8eeeb;--soft:#a3b2ab;--line:#33413b;--bg:#131a17;--card:#1b2420;--go:#7fd1ae;--warn:#f2bd7a;--warnbg:#3a2a14}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 system-ui,sans-serif}
main{max-width:860px;margin:auto;padding:32px 16px 64px}h1{font-size:28px;line-height:1.2;margin:0 0 4px}
h2{font-size:19px;margin:36px 0 12px}h3{font-size:18px;line-height:1.3;margin:0}h4{margin:16px 0 4px;font-size:15px}
p{margin:6px 0}.soft{color:var(--soft)}.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:18px;margin:12px 0}
.top{display:flex;gap:16px;justify-content:space-between}.score{font-size:30px;line-height:1;font-weight:700;color:var(--go);font-variant-numeric:tabular-nums}
.flag{background:var(--warnbg);color:var(--warn);border-radius:6px;padding:6px 10px;margin:8px 0;font-size:15px}
details{border-top:1px solid var(--line);margin-top:12px;padding-top:10px}summary{cursor:pointer;font-weight:600}
dt{font-weight:600;margin-top:10px}dd{margin:0}blockquote{margin:4px 0 0;padding-left:10px;border-left:2px solid var(--line);color:var(--soft)}
ul{padding-left:20px;margin:6px 0}.check{list-style:none;margin-left:-20px}.plain{list-style:none;padding:0}.plain li{border-top:1px solid var(--line);padding:10px 0}a{color:var(--go)}
"""


def _markdown(text):
    """Just enough for the drafts: headings, checklists, bullets, paragraphs."""
    out, in_list = [], False
    for line in text.strip().splitlines():
        item = re.match(r"- (?:\[( |x)\] )?(.+)", line)
        if bool(item) != in_list:
            out.append("<ul>" if item else "</ul>")
            in_list = bool(item)
        if item:
            mark = {"x": "☑ ", " ": "☐ ", None: ""}[item[1]]
            kind = ' class="check"' if mark else ""
            out.append(f"<li{kind}>{mark}{escape(item[2])}</li>")
        elif line.startswith("## "):
            out.append(f"<h4>{escape(line[3:])}</h4>")
        elif line.strip():
            out.append(f"<p>{escape(line)}</p>")
    return "".join(out) + ("</ul>" if in_list else "")


def _day(iso):
    day = date.fromisoformat(iso)
    return f"{day:%B} {day.day}, {day.year}"


def _facts(listing, today):
    floor, ceiling = listing["award_floor"], listing["award_ceiling"]
    award = f"${floor:,} to ${ceiling:,}" if floor and ceiling else f"up to ${ceiling:,}" if ceiling else "award not posted"
    closes = "no deadline posted"
    if listing["closes"]:
        days = (date.fromisoformat(listing["closes"]) - today).days
        closes = f"closes {_day(listing['closes'])} ({days} days)" if days >= 0 else f"closed {_day(listing['closes'])}"
    return f"{escape(listing['agency'])} · {award} · {closes}"


def _title(listing):
    title = escape(listing["title"])
    return f'<a href="{escape(listing["url"])}">{title}</a>' if listing["url"] else title


def _card(row, rubric, today):
    listing = row["listing"]
    flags = "".join(f'<div class="flag">{escape(f)}</div>' for f in row["flags"] + row["score_flags"])
    why = "".join(
        f"<dt>{name.title()}: {row['scores'][name]['points']} of {spec['max']}</dt><dd>{escape(row['scores'][name]['why'])}"
        f"<blockquote>{escape(row['scores'][name].get('quote') or 'Not covered in the description')}</blockquote></dd>"
        for name, spec in rubric["dimensions"].items())
    draft = f"<details><summary>Draft</summary>{_markdown(row['draft'])}</details>" if row.get("draft") else ""
    waiting = '<div class="flag">Draft not written yet.</div>' if row["tier"] == "draft" and not draft else ""
    return (f'<article class="card"><div class="top"><div><h3>{_title(listing)}</h3><p class="soft">{_facts(listing, today)}</p></div>'
            f'<div class="score">{row["total"]}</div></div>'
            f"<p><strong>Main risk:</strong> {escape(row['stretch'])}</p>{flags}{waiting}"
            f"<details><summary>Why this score</summary><dl>{why}</dl></details>{draft}</article>")


def render(rows, last_scan, profile, rubric, today):
    rows = list(rows.values())
    open_rows = sorted((r for r in rows if r["status"] in ("scored", "drafted")), key=lambda r: -r["total"])

    def cards(tier):
        return "".join(_card(r, rubric, today) for r in open_rows if r["tier"] == tier) or '<p class="soft">None today.</p>'

    def lines(items):
        if not items:
            return '<p class="soft">None today.</p>'
        return '<ul class="plain">' + "".join(
            f"<li><strong>{_title(r['listing'])}</strong><br>{escape(text)}</li>" for r, text in items) + "</ul>"

    problems = list(last_scan["warnings"])
    if last_scan["date"] != today.isoformat():
        problems.insert(0, f"The last scan was {_day(last_scan['date'])}. This page may be missing newer grants.")
    unread = sum(r["status"] == "found" for r in rows)
    if unread:
        problems.append(f"Listings not scored yet: {unread}.")
    warnings = "".join(f'<div class="flag">{escape(p)}</div>' for p in problems)
    passed = [(r, " ".join([f"Scored {r['total']}.", r["stretch"], *r["score_flags"]])) for r in open_rows if r["tier"] == "pass"]
    stopped = [(r, r["reason"]) for r in rows if r["status"] == "stopped"]
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Grant review queue</title><style>{STYLE}</style></head><body><main>
<h1>Grants to review</h1><p class="soft">{escape(profile['name'])} · {_day(today.isoformat())}</p>{warnings}
<h2>Drafts for your decision</h2>{cards('draft')}
<h2>Near misses</h2>{cards('near miss')}
<h2>Read and passed</h2>{lines(passed)}
<h2>Stopped by a hard rule</h2>{lines(stopped)}
</main></body></html>
"""
