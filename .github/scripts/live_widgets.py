"""Draw the live profile widgets from the GitHub API. Uses only the standard library.

Usage:  GITHUB_TOKEN=... python live_widgets.py <user> <output folder>
"""
import datetime as dt
import json
import os
import pathlib
import sys
import urllib.request
from xml.sax.saxutils import escape

# Repositories to leave out of the "Latest work" widget.
HIDDEN = {"Lovell06", "LogicTree", "Research2627"}
MAX_REPOS = 4

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date weekday contributionCount } }
      }
    }
    repositories(first: 20, privacy: PUBLIC, isFork: false, ownerAffiliations: OWNER,
                 orderBy: {field: PUSHED_AT, direction: DESC}) {
      nodes {
        name
        defaultBranchRef { target { ... on Commit { messageHeadline committedDate } } }
      }
    }
  }
}
"""

SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'DejaVu Sans Mono',monospace"
THEMES = {
    "light": dict(bg="#ffffff", edge="#d1d9e0", ink="#1f2328", sub="#59636e", empty="#e6ebfa",
                  bars=["#74a9e6", "#1971c2", "#7048e8", "#e8590c"],
                  names=["#1864ab", "#237032", "#b03a0b", "#6236d9"],
                  cards=["#d0e8ff", "#d3f4d9", "#ffe3c2", "#e5dbff"]),
    "dark": dict(bg="#0d1117", edge="#30363d", ink="#f0f6fc", sub="#9198a1", empty="#1a2342",
                 bars=["#3b6fb5", "#4dabf7", "#9775fa", "#ff922b"],
                 names=["#74c0fc", "#69db7c", "#ffa94d", "#b197fc"],
                 cards=["#123456", "#17401f", "#4a2b10", "#2f2456"]),
}


def fetch(login):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"],
                 "Content-Type": "application/json", "User-Agent": login})
    with urllib.request.urlopen(request, timeout=30) as response:
        body = json.load(response)
    if body.get("errors"):
        raise SystemExit(f"GitHub API error: {body['errors']}")
    return body["data"]["user"]


def text(x, y, value, size, fill, weight=400, anchor="start", extra=""):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" '
            f'text-anchor="{anchor}" {extra}>{escape(value)}</text>')


def shade(color, factor):
    return "#" + "".join(f"{int(int(color[i:i + 2], 16) * factor):02x}" for i in (1, 3, 5))


def document(width, height, title, description, css, body, theme):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" '
            f'height="{height}" role="img" aria-labelledby="t d" font-family="{SANS}">'
            f'<title id="t">{escape(title)}</title><desc id="d">{escape(description)}</desc>'
            f'<style>{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>'
            f'<rect x=".75" y=".75" width="{width - 1.5}" height="{height - 1.5}" rx="11" fill="{theme["bg"]}" '
            f'stroke="{theme["edge"]}" stroke-width="1.5"/>{body}</svg>')


def day_label(date):
    return f"{date.day} {date:%B}"


def skyline(calendar, theme):
    """One year of contributions as a row of blocks: one block a day, height = count."""
    weeks = calendar["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    peak = max(days, key=lambda d: d["contributionCount"])
    top = max(peak["contributionCount"], 1)
    active = sum(d["contributionCount"] > 0 for d in days)
    unit = 125 / top

    def point(week, day, z=0.0):
        return 92 + week * 15.6 - day * 7.2, 205 + week * 2.5 + day * 7.4 - z

    def face(points, fill):
        return f'<path d="M{"L".join(f"{x:.1f} {y:.1f}" for x, y in points)}z" fill="{fill}"/>'

    body, month = "", None
    for w, week in enumerate(weeks):
        blocks = ""
        for d in week["contributionDays"]:
            count, r = d["contributionCount"], d["weekday"]
            a, b, c, e = (w, r), (w + .84, r), (w + .84, r + .84), (w, r + .84)
            if not count:
                body += face([point(*p) for p in (a, b, c, e)], theme["empty"])
                continue
            h = count * unit
            level = min(3, int(4 * (count - 1) / top)) if top > 4 else min(3, count - 1)
            color = theme["bars"][level]
            blocks += ('<g class="b">'
                       + face([point(*e), point(*c), point(*c, h), point(*e, h)], shade(color, .8))
                       + face([point(*b), point(*c), point(*c, h), point(*b, h)], shade(color, .62))
                       + face([point(*p, h) for p in (a, b, c, e)], color) + "</g>")
        if blocks:
            body += f'<g style="--w:{w}">{blocks}</g>'
        first = dt.date.fromisoformat(week["contributionDays"][0]["date"])
        if first.month != month and first.day <= 7:
            x, y = point(w, 7)
            body += text(round(x), round(y + 20), f"{first:%b}", 16, theme["sub"])
        month = first.month if first.day <= 7 else month

    total = calendar["totalContributions"]
    peak_day = day_label(dt.date.fromisoformat(peak["date"]))
    summary = f"{active} active days. Busiest day: {peak_day}, with {peak['contributionCount']}."
    head = (text(40, 50, f"{total} contributions in the last year", 24, theme["ink"], 700)
            + text(40, 78, summary, 18, theme["sub"]))
    css = (".b{transform-box:fill-box;transform-origin:50% 100%;animation:g 16s cubic-bezier(.2,.8,.3,1) infinite;"
           "animation-delay:calc(var(--w)*35ms)}"
           "@keyframes g{0%{transform:scaleY(0)}6%,94%{transform:scaleY(1)}100%{transform:scaleY(0)}}")
    return document(1000, 430, "Contribution skyline",
                    f"{total} contributions in the last year. {summary}", css, head + body, theme)


def latest_work(repositories, theme):
    """The newest commit in each recently updated repository, typed out like a terminal."""
    rows = []
    for repo in repositories:
        commit = (repo.get("defaultBranchRef") or {}).get("target") or {}
        if repo["name"] not in HIDDEN and commit.get("messageHeadline"):
            rows.append((repo["name"], commit["messageHeadline"], commit["committedDate"]))
    rows = sorted(rows, key=lambda row: row[2], reverse=True)[:MAX_REPOS]
    height = 100 + 74 * len(rows)
    body = text(40, 50, "Latest commit in each project", 24, theme["ink"], 700)
    css = ""
    for i, (name, message, date) in enumerate(rows):
        y = 102 + i * 74
        message = message if len(message) <= 72 else message[:71].rstrip() + "…"
        when = dt.datetime.fromisoformat(date.replace("Z", "+00:00"))
        color = theme["names"][i % 4]
        start, end = i * 5, 5 + i * 5
        css += f"@keyframes k{i}{{0%,{start}%{{width:0}}{end}%,96%{{width:920px}}100%{{width:0}}}}"
        body += (f'<rect x="40" y="{y - 26}" width="920" height="64" rx="8" fill="{theme["cards"][i % 4]}"/>'
                 f'<clipPath id="c{i}"><rect x="40" y="{y - 26}" width="920" height="64" '
                 f'style="animation:k{i} 18s steps(40) infinite"/></clipPath><g clip-path="url(#c{i})">'
                 + text(58, y, name, 19, color, 700)
                 + text(942, y, f"{day_label(when.date())} {when.year}", 16, theme["ink"], anchor="end")
                 + text(58, y + 25, message, 17, theme["ink"], extra=f'font-family="{MONO}"') + "</g>")
    y = 102 + len(rows) * 74 - 22
    css += "@keyframes o{50%{opacity:0}}.o{animation:o 1.1s steps(1) infinite}"
    body += f'<rect class="o" x="40" y="{y}" width="11" height="4" fill="{theme["ink"]}"/>'
    description = "; ".join(f"{name}: {message}" for name, message, _ in rows)
    return document(1000, height, "Latest work", description, css, body, theme)


def main():
    login, folder = sys.argv[1], pathlib.Path(sys.argv[2])
    user = fetch(login)
    folder.mkdir(parents=True, exist_ok=True)
    for name, theme in THEMES.items():
        (folder / f"skyline-{name}.svg").write_text(
            skyline(user["contributionsCollection"]["contributionCalendar"], theme), encoding="utf-8")
        (folder / f"latest-{name}.svg").write_text(
            latest_work(user["repositories"]["nodes"], theme), encoding="utf-8")


if __name__ == "__main__":
    main()
