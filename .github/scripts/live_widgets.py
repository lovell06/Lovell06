"""Draw the live profile widgets from the GitHub API. Uses only the standard library.

Usage:  GITHUB_TOKEN=... python live_widgets.py <user> <output folder>
"""
import datetime as dt
import json
import os
import pathlib
import sys
import textwrap
import unicodedata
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
        defaultBranchRef { target { ... on Commit { oid messageHeadline committedDate } } }
      }
    }
  }
}
"""

SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'DejaVu Sans Mono',monospace"
THEMES = {
    "light": dict(bg="#ffffff", edge="#d1d9e0", ink="#1f2328", sub="#59636e", empty="#e6ebfa",
                  bars=["#a5b8ff", "#5f7bf0", "#344fc7", "#f59f00"],
                  blue="#304aca", gold="#895900", rail="#98aaf4", message="#394568",
                  grid="#1f2328", opacity=".06"),
    "dark": dict(bg="#0d1117", edge="#30363d", ink="#f0f6fc", sub="#9198a1", empty="#1a2342",
                 bars=["#4058ad", "#6383ff", "#a5b8ff", "#ffd43b"],
                 blue="#a5b8ff", gold="#ffd43b", rail="#5266a5", message="#c4ceef",
                 grid="#ffffff", opacity=".055"),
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


def banner_grid(width, height, theme):
    """Match the banner’s 40-unit grid and half-cell vertical offset."""
    return (f'<defs><pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">'
            f'<path d="M.5 0v40M0 20h40" stroke="{theme["grid"]}" stroke-opacity="{theme["opacity"]}"/>'
            f'</pattern></defs><rect x="2" y="2" width="{width - 4}" height="{height - 4}" '
            f'rx="10" fill="url(#grid)"/>')


def document(width, height, title, description, css, body, theme):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" '
            f'height="{height}" role="img" aria-labelledby="t d" font-family="{SANS}">'
            f'<title id="t">{escape(title)}</title><desc id="d">{escape(description)}</desc>'
            f'<style>{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>'
            f'<rect x=".75" y=".75" width="{width - 1.5}" height="{height - 1.5}" rx="11" fill="{theme["bg"]}" '
            f'stroke="{theme["edge"]}" stroke-width="1.5"/>{banner_grid(width, height, theme)}{body}</svg>')


def day_label(date):
    return f"{date.day} {date:%B}"


def skyline(calendar, theme, *, mobile=False):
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
    labels = ""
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
            if not mobile:
                body += text(round(x), round(y + 20), f"{first:%b}", 16, theme["sub"])
            elif first.month in (1, 4, 7, 10) and w >= 2:
                labels += text(round(x * .4), round(y * .4 + 20), f"{first:%b}", 15, theme["sub"])
        month = first.month if first.day <= 7 else month

    total = calendar["totalContributions"]
    peak_day = day_label(dt.date.fromisoformat(peak["date"]))
    summary = f"{active} active days. Busiest day: {peak_day}, with {peak['contributionCount']}."
    head = (text(40, 50, f"{total} contributions in the last year", 24, theme["blue"], 700)
            + text(40, 78, summary, 18, theme["sub"]))
    css = (".b{transform-box:fill-box;transform-origin:50% 100%;animation:g 16s cubic-bezier(.2,.8,.3,1) infinite;"
           "animation-delay:calc(var(--w)*35ms)}"
           "@keyframes g{0%{transform:scaleY(0)}6%,94%{transform:scaleY(1)}100%{transform:scaleY(0)}}")
    if mobile:
        # Scale only the geometry. Keep the caption and month labels readable.
        head = (text(20, 33, f"{total:,} contributions", 23, theme["blue"], 700)
                + text(20, 60, f"Past year · {active} active days", 17, theme["message"]))
        if active:
            head += text(20, 85, f"Peak of {top} on {peak_day}", 16, theme["sub"])
        chart = f'<g transform="translate(0 64)"><g transform="scale(.4)">{body}</g>{labels}</g>'
        return document(400, 259, "Contribution skyline", f"{total} contributions. {summary}",
                        css, head + chart, theme)
    return document(1000, 430, "Contribution skyline",
                    f"{total} contributions in the last year. {summary}", css, head + body, theme)


TIMELINE_CSS = """
.cube{animation:float 4s ease-in-out infinite}
@keyframes float{50%{transform:translateY(-3px)}}
.halo{opacity:.15;animation:pulse 4s ease-in-out infinite}
@keyframes pulse{50%{opacity:.32}}
.flow{stroke-dasharray:12 300;animation:travel 5s linear infinite}
@keyframes travel{from{stroke-dashoffset:12}to{stroke-dashoffset:-300}}
"""


def cube(color, i):
    body = f'<g class="cube" style="animation-delay:-{i}s">'
    if not i:
        body += f'<circle class="halo" r="24" fill="{color}"/>'
    body += (f'<path d="M0 -17L17 -8 0 1 -17 -8Z" fill="{color}"/>'
             f'<path d="M-17 -8L0 1V18L-17 9Z" fill="{shade(color, .8)}"/>'
             f'<path d="M17 -8L0 1V18L17 9Z" fill="{shade(color, .62)}"/>'
             '</g>')
    return body


def timeline(rows, theme):
    """Branch off a shared time axis to a separate cube for each project."""
    blue, gold = theme["bars"][1], theme["bars"][3]
    height = 74 * (len(rows) - 1)
    body = ""
    if height:
        rail = f'M46 0v{height}'
        body += (f'<path d="{rail}" stroke="{theme["rail"]}" stroke-width="3"/>'
                 f'<path class="flow" d="{rail}" stroke="{gold}" stroke-width="3"/>')

    for i in range(len(rows)):
        y = i * 74
        color = blue if i else gold
        branch = "M46 0H90" if not i else "M46 -36C46 -10 76 -24 90 0"
        body += (f'<g transform="translate(0 {y})">'
                 f'<path d="{branch}" fill="none" stroke="{theme["rail"]}" stroke-width="3"/>'
                 f'<circle cx="46" r="5" fill="{theme["bg"]}" stroke="{color}" stroke-width="3"/>'
                 '<g transform="translate(90 0)">')
        body += cube(color, i) + "</g></g>"
    return f'<g transform="translate(0 132)">{body}</g>'


def mobile_latest(rows, theme, description):
    """Use one row per project, with separate metadata and wrapped subject lines."""
    subtitle = "Latest commits on default branches" if rows else "No recent commits to show"
    body = (text(20, 35, "Recent work", 23, theme["blue"], 700)
            + text(20, 62, subtitle, 17, theme["message"]))
    y = 103
    last = y + 12
    for i, (name, message, date, short_hash) in enumerate(rows):
        when = dt.date.fromisoformat(date[:10])
        accent = theme["blue"] if i else theme["gold"]
        # Allow extra space for wide letters and double-width commit characters.
        if len(name) > 23:
            name = name[:22] + "…"
        if i:
            body += f'<path d="M32 {last}V{y - 22}" stroke="{theme["rail"]}" stroke-width="2"/>'
        # Reuse one floating cube at each variable-height stop.
        body += (f'<g transform="translate(32 {y - 7}) scale(.8)">'
                 + cube(theme["bars"][1 if i else 3], i) + "</g>"
                 + text(60, y, name, 19, theme["ink"], 700, extra=f'font-family="{MONO}"')
                 + text(60, y + 25, f"{when.day} {when:%b %Y}", 16, theme["sub"])
                 + text(380, y + 25, short_hash, 16, accent, 600, "end", f'font-family="{MONO}"'))
        last = y + 8
        wide = any(unicodedata.east_asian_width(c) in ("W", "F") for c in message)
        width = 15 if wide else 31
        lines = textwrap.wrap(message, width=width)
        if len(lines) > 3:
            lines[2] = lines[2][:width - 1].rstrip() + "…"
        for line in lines[:3]:
            y += 22
            body += text(60, y + 29, line, 16, theme["message"], extra=f'font-family="{MONO}"')
        y += 74
    return document(400, y - 17, "Recent work", description or subtitle, TIMELINE_CSS, body, theme)


def latest_work(repositories, theme, *, mobile=False):
    """Show the latest default-branch commit for each recently updated project."""
    rows = []
    for repo in repositories:
        commit = (repo.get("defaultBranchRef") or {}).get("target") or {}
        if repo["name"] not in HIDDEN and commit.get("messageHeadline"):
            rows.append((repo["name"], commit["messageHeadline"], commit["committedDate"], commit["oid"][:7]))
    rows = sorted(rows, key=lambda row: row[2], reverse=True)[:MAX_REPOS]
    description = "; ".join(f"{name} ({oid}): {message}" for name, message, _, oid in rows)
    if mobile:
        return mobile_latest(rows, theme, description)
    height = 112 + 74 * len(rows)
    subtitle = "Latest commit on each project’s default branch" if rows else "No recent commits to show"
    body = (text(40, 50, "Recent work", 24, theme["blue"], 700)
            + text(40, 78, subtitle, 18, theme["sub"]))
    if rows:
        body += timeline(rows, theme)
    mono = f'font-family="{MONO}"'
    for i, (name, message, date, short_hash) in enumerate(rows):
        y = 130 + i * 74
        when = dt.datetime.fromisoformat(date.replace("Z", "+00:00"))
        name = name if len(name) <= 32 else name[:31] + "…"
        message = message if len(message) <= 72 else message[:71].rstrip() + "…"
        accent = theme["blue"] if i else theme["gold"]
        body += (text(132, y, name, 20, theme["ink"], 700)
                 + text(854, y, f"{day_label(when.date())} {when.year}", 16, theme["sub"], anchor="end")
                 + f'<rect x="872" y="{y - 20}" width="88" height="27" rx="6" fill="{accent}" opacity=".12"/>'
                 + text(916, y - 1, short_hash, 16, accent, 600, "middle", mono)
                 + text(132, y + 26, message, 17, theme["message"], extra=mono))
    return document(1000, height, "Recent work", description or subtitle, TIMELINE_CSS, body, theme)


def main():
    login, folder = sys.argv[1], pathlib.Path(sys.argv[2])
    user = fetch(login)
    folder.mkdir(parents=True, exist_ok=True)
    for name, theme in THEMES.items():
        for mobile in (False, True):
            suffix = f"mobile-{name}" if mobile else name
            (folder / f"skyline-{suffix}.svg").write_text(
                skyline(user["contributionsCollection"]["contributionCalendar"], theme, mobile=mobile),
                encoding="utf-8")
            (folder / f"latest-{suffix}.svg").write_text(
                latest_work(user["repositories"]["nodes"], theme, mobile=mobile), encoding="utf-8")


if __name__ == "__main__":
    main()
