#!/usr/bin/env python3
"""Generate a compact, live GitHub profile statistics SVG."""
import json
import os
import urllib.request
from datetime import datetime, timedelta, timezone
from html import escape

TOKEN = os.environ["GITHUB_TOKEN"]
USERNAME = os.environ.get("GITHUB_USERNAME", "ahnaf-hossain2")
today = datetime.now(timezone.utc)
start = today - timedelta(days=365)

query = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    login
    name
    followers { totalCount }
    repositories(ownerAffiliations: OWNER, privacy: PUBLIC, first: 100) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
    contributionsCollection(from: $from, to: $to) {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      contributionCalendar { totalContributions }
    }
  }
}
"""

payload = {
    "query": query,
    "variables": {
        "login": USERNAME,
        "from": start.isoformat().replace("+00:00", "Z"),
        "to": today.isoformat().replace("+00:00", "Z"),
    },
}
request = urllib.request.Request(
    "https://api.github.com/graphql",
    data=json.dumps(payload).encode(),
    headers={
        "Authorization": f"Bearer {TOKEN}",
        "Content-Type": "application/json",
        "User-Agent": "github-profile-stats-generator",
    },
)
with urllib.request.urlopen(request, timeout=30) as response:
    result = json.load(response)

if result.get("errors"):
    raise RuntimeError(json.dumps(result["errors"]))
user = result["data"]["user"]
if user is None:
    raise RuntimeError(f"GitHub user not found: {USERNAME}")

repos = user["repositories"]["nodes"]
repo_count = user["repositories"]["totalCount"]
stars = sum(repo["stargazerCount"] for repo in repos)
followers = user["followers"]["totalCount"]
contrib = user["contributionsCollection"]
commits = contrib["totalCommitContributions"]
prs = contrib["totalPullRequestContributions"]
issues = contrib["totalIssueContributions"]
contributions = contrib["contributionCalendar"]["totalContributions"]

language_totals = {}
language_colors = {}
for repo in repos:
    for edge in repo["languages"]["edges"]:
        name = edge["node"]["name"]
        language_totals[name] = language_totals.get(name, 0) + edge["size"]
        language_colors[name] = edge["node"].get("color") or "#9FE870"
top_languages = sorted(language_totals.items(), key=lambda item: item[1], reverse=True)[:5]
total_bytes = sum(value for _, value in top_languages) or 1

def esc(value):
    return escape(str(value), quote=True)

def stat_card(x, label, value, sub):
    return f'''
      <g transform="translate({x},112)">
        <rect width="190" height="92" rx="12" fill="#101a14" stroke="#29452f"/>
        <text x="18" y="27" class="muted">{esc(label)}</text>
        <text x="18" y="61" class="number">{value:,}</text>
        <text x="18" y="80" class="tiny">{esc(sub)}</text>
      </g>'''

cards = "".join([
    stat_card(28, "PUBLIC REPOSITORIES", repo_count, "owned repositories"),
    stat_card(230, "TOTAL STARS", stars, "across owned public repos"),
    stat_card(432, "FOLLOWERS", followers, "GitHub community"),
    stat_card(634, "CONTRIBUTIONS", contributions, "last 12 months"),
])

language_rows = []
for index, (name, size) in enumerate(top_languages):
    y = 235 + index * 20
    pct = size / total_bytes * 100
    width = max(2, 300 * pct / 100)
    color = esc(language_colors.get(name, "#9FE870"))
    language_rows.append(
        f'<text x="30" y="{y}" class="lang">{esc(name)}</text>'
        f'<rect x="150" y="{y-11}" width="300" height="8" rx="4" fill="#1b2b20"/>'
        f'<rect x="150" y="{y-11}" width="{width:.1f}" height="8" rx="4" fill="{color}"/>'
        f'<text x="465" y="{y}" class="muted">{pct:.1f}%</text>'
    )

name = user.get("name") or user["login"]
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="370" viewBox="0 0 900 370" role="img" aria-labelledby="title desc">
  <title id="title">{esc(name)} — GitHub statistics</title>
  <desc id="desc">Automatically updated GitHub statistics for {esc(USERNAME)}.</desc>
  <defs>
    <linearGradient id="glow" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#b7ff5c"/><stop offset="1" stop-color="#39d98a"/>
    </linearGradient>
    <style>
      .title{{font:700 23px 'Segoe UI',Arial,sans-serif;fill:#e8ffe9}}
      .muted{{font:11px 'Segoe UI',Arial,sans-serif;fill:#8fae96;letter-spacing:1px}}
      .number{{font:700 27px 'Segoe UI',Arial,sans-serif;fill:#c8ff86}}
      .tiny{{font:10px 'Segoe UI',Arial,sans-serif;fill:#78947e}}
      .lang{{font:12px 'Segoe UI',Arial,sans-serif;fill:#d7ead9}}
      .metric{{font:12px 'Segoe UI',Arial,sans-serif;fill:#c8ff86}}
    </style>
  </defs>
  <rect x="1" y="1" width="898" height="368" rx="18" fill="#07100b" stroke="#29452f"/>
  <circle cx="850" cy="45" r="75" fill="#75ff4c" opacity=".045"/>
  <circle cx="850" cy="45" r="48" fill="#75ff4c" opacity=".035"/>
  <text x="28" y="43" class="title">{esc(name.upper())} <tspan fill="#9cff57">/ GITHUB STATS</tspan></text>
  <text x="29" y="68" class="muted">@{esc(USERNAME)} · LIVE PROFILE DATA</text>
  <rect x="755" y="25" width="116" height="25" rx="12" fill="#142619" stroke="#477b3e"/>
  <circle cx="770" cy="37.5" r="4" fill="#9cff57"/>
  <text x="781" y="41" class="tiny" fill="#c8ff86">AUTO-UPDATED</text>
  {cards}
  <text x="28" y="220" class="muted">TOP LANGUAGES BY CODE SIZE</text>
  {''.join(language_rows) if language_rows else '<text x="30" y="250" class="muted">No public language data yet</text>'}
  <line x1="540" y1="216" x2="540" y2="337" stroke="#29452f"/>
  <text x="575" y="220" class="muted">ACTIVITY · LAST 12 MONTHS</text>
  <text x="575" y="258" class="metric">{commits:,} <tspan class="muted">COMMITS</tspan></text>
  <text x="575" y="286" class="metric">{prs:,} <tspan class="muted">PULL REQUESTS</tspan></text>
  <text x="575" y="314" class="metric">{issues:,} <tspan class="muted">ISSUES</tspan></text>
  <text x="28" y="350" class="tiny">Generated from GitHub GraphQL API · Updated {today.strftime('%Y-%m-%d %H:%M UTC')}</text>
</svg>
'''

os.makedirs("assets", exist_ok=True)
with open("assets/github-stats.svg", "w", encoding="utf-8") as output:
    output.write(svg)
print(f"Generated stats for {USERNAME}: {repo_count} repos, {stars} stars, {contributions} contributions.")
