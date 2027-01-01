#!/usr/bin/env python3
"""Generate equal-height Tokyo Night SVG stats cards for a GitHub profile README.

Shows a clear distinction between Public and Private contributions using only
Python stdlib and GitHub Actions' built-in GITHUB_TOKEN (zero PATs needed).
"""

import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "Ayushsingh568")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUTPUT_DIR = Path(os.environ.get("OUTPUT_DIR", "assets"))

QUERY = """
query($login: String!) {
  user(login: $login) {
    name
    login
    followers { totalCount }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      nodes {
        name
        stargazerCount
        forkCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
      totalPullRequestContributions
      totalIssueContributions
    }
  }
}
"""

# Tokyo Night palette
BG = "#1a1b27"
BORDER = "#2f354a"
TITLE = "#70a5fd"
TEXT = "#c0caf5"
MUTED = "#a9b1d6"
ACCENT = "#38bdae"
TRACK = "#292e42"
DEFAULT_COLOR = "#70a5fd"

CARD_WIDTH = 450
CARD_HEIGHT = 185


def fetch_github_data(username: str, token: str) -> dict:
    payload = json.dumps({"query": QUERY, "variables": {"login": username}}).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/vnd.github+json",
        "User-Agent": "github-profile-stats-generator",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub GraphQL error {exc.code}: {err_body}") from exc

    if body.get("errors"):
        raise RuntimeError(f"GraphQL errors: {body['errors']}")
    return body["data"]["user"]


def xml_escape(text: str) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )


def render_stats_svg(user: dict) -> str:
    display_name = user.get("name") or user["login"]
    repos = user["repositories"]["nodes"]
    public_repos = user["repositories"]["totalCount"]
    total_stars = sum(r.get("stargazerCount", 0) for r in repos)
    contrib = user["contributionsCollection"]
    public_commits = contrib["totalCommitContributions"]
    private_commits = contrib["restrictedContributionsCount"]
    total_commits = public_commits + private_commits
    public_prs = contrib["totalPullRequestContributions"]
    followers = user["followers"]["totalCount"]

    rows = [
        ("Public Commits (1y)", public_commits),
        ("Private Commits (1y)", private_commits),
        ("Public PRs", public_prs),
        ("Public Repos", public_repos),
    ]
    if total_stars > 0:
        rows.append(("Total Stars", total_stars))
    rows.append(("Followers", followers))

    top_y = 62 if len(rows) == 5 else 59
    step_y = 24 if len(rows) == 5 else 21
    row_lines = []
    y = top_y
    for label, value in rows:
        row_lines.append(
            f'  <text x="25" y="{y}" class="label">{xml_escape(label)}</text>\n'
            f'  <text x="262" y="{y}" class="value">{xml_escape(f"{value:,}")}</text>'
        )
        y += step_y

    # Segmented ring showing public vs private share of total commits
    radius = 40
    circumference = 2 * 3.14159265 * radius
    total_for_ring = total_commits or 1
    pub_dash = circumference * (public_commits / total_for_ring)
    priv_dash = circumference * (private_commits / total_for_ring)

    return f"""<svg width="{CARD_WIDTH}" height="{CARD_HEIGHT}" viewBox="0 0 {CARD_WIDTH} {CARD_HEIGHT}" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="titleId">
  <title id="titleId">{xml_escape(display_name)}'s GitHub Stats</title>
  <style>
    .title {{ font: 600 18px 'Segoe UI', Ubuntu, Sans-Serif; fill: {TITLE}; }}
    .label {{ font: 600 13px 'Segoe UI', Ubuntu, Sans-Serif; fill: {MUTED}; }}
    .value {{ font: 700 13px 'Segoe UI', Ubuntu, Sans-Serif; fill: {TEXT}; text-anchor: end; }}
    .ring-text {{ font: 700 16px 'Segoe UI', Ubuntu, Sans-Serif; fill: {TEXT}; text-anchor: middle; dominant-baseline: central; }}
    .ring-sub {{ font: 600 11px 'Segoe UI', Ubuntu, Sans-Serif; fill: {MUTED}; text-anchor: middle; }}
    .legend {{ font: 600 10px 'Segoe UI', Ubuntu, Sans-Serif; fill: {MUTED}; }}
  </style>
  <rect x="0.5" y="0.5" rx="8" width="{CARD_WIDTH - 1}" height="{CARD_HEIGHT - 1}" fill="{BG}" stroke="{BORDER}"/>
  <text x="25" y="34" class="title">{xml_escape(display_name)}'s GitHub Stats</text>
{chr(10).join(row_lines)}
  <g transform="translate(362, 92)">
    <circle cx="0" cy="0" r="{radius}" stroke="{TRACK}" stroke-width="6" fill="none"/>
    <circle cx="0" cy="0" r="{radius}" stroke="{ACCENT}" stroke-width="6" fill="none"
            stroke-dasharray="{pub_dash:.1f} {circumference:.1f}"
            transform="rotate(-90)"/>
    <circle cx="0" cy="0" r="{radius}" stroke="{TITLE}" stroke-width="6" fill="none"
            stroke-dasharray="{priv_dash:.1f} {circumference:.1f}"
            stroke-dashoffset="{-pub_dash:.1f}"
            transform="rotate(-90)"/>
    <text x="0" y="-2" class="ring-text">{total_commits:,}</text>
    <text x="0" y="54" class="ring-sub">total commits</text>
    <circle cx="-38" cy="72" r="3.5" fill="{ACCENT}"/>
    <text x="-30" y="75.5" class="legend">Public</text>
    <circle cx="10" cy="72" r="3.5" fill="{TITLE}"/>
    <text x="18" y="75.5" class="legend">Private</text>
  </g>
</svg>
"""


def render_top_langs_svg(user: dict, max_langs: int = 5) -> str:
    totals: dict[str, dict] = {}
    for repo in user["repositories"]["nodes"]:
        for edge in repo.get("languages", {}).get("edges", []):
            name = edge["node"]["name"]
            color = edge["node"].get("color") or DEFAULT_COLOR
            size = edge["size"]
            if name not in totals:
                totals[name] = {"size": 0, "color": color}
            totals[name]["size"] += size

    grand_total = sum(v["size"] for v in totals.values()) or 1
    top = sorted(totals.items(), key=lambda item: item[1]["size"], reverse=True)[:max_langs]
    shown_total = sum(v["size"] for _, v in top) or 1

    bar_x, bar_y, bar_w, bar_h = 25, 54, 400, 10
    cur_x = float(bar_x)
    segments = []
    for name, meta in top:
        seg_w = (meta["size"] / shown_total) * bar_w
        if seg_w > 0:
            segments.append(
                f'    <rect x="{cur_x:.2f}" y="{bar_y}" width="{seg_w:.2f}" height="{bar_h}" fill="{meta["color"]}"/>'
            )
            cur_x += seg_w

    legend_items = []
    for idx, (name, meta) in enumerate(top):
        pct = (meta["size"] / grand_total) * 100
        col = idx % 2
        row = idx // 2
        lx = 25 + col * 205
        ly = 96 + row * 30
        legend_items.append(
            f'  <circle cx="{lx + 5}" cy="{ly - 4}" r="5" fill="{meta["color"]}"/>\n'
            f'  <text x="{lx + 17}" y="{ly}" class="lang">{xml_escape(name)} '
            f'<tspan class="pct">{pct:.1f}%</tspan></text>'
        )

    return f"""<svg width="{CARD_WIDTH}" height="{CARD_HEIGHT}" viewBox="0 0 {CARD_WIDTH} {CARD_HEIGHT}" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="titleId">
  <title id="titleId">Most Used Languages</title>
  <defs>
    <clipPath id="barClip">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="5"/>
    </clipPath>
  </defs>
  <style>
    .title {{ font: 600 18px 'Segoe UI', Ubuntu, Sans-Serif; fill: {TITLE}; }}
    .lang {{ font: 600 13px 'Segoe UI', Ubuntu, Sans-Serif; fill: {TEXT}; }}
    .pct {{ font: 400 12.5px 'Segoe UI', Ubuntu, Sans-Serif; fill: {MUTED}; }}
  </style>
  <rect x="0.5" y="0.5" rx="8" width="{CARD_WIDTH - 1}" height="{CARD_HEIGHT - 1}" fill="{BG}" stroke="{BORDER}"/>
  <text x="25" y="34" class="title">Most Used Languages</text>
  <g clip-path="url(#barClip)">
    <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" fill="{TRACK}"/>
{chr(10).join(segments)}
  </g>
{chr(10).join(legend_items)}
</svg>
"""


def main() -> int:
    user = fetch_github_data(USERNAME, TOKEN)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUTPUT_DIR / "stats.svg").write_text(render_stats_svg(user), encoding="utf-8")
    (OUTPUT_DIR / "top-langs.svg").write_text(render_top_langs_svg(user), encoding="utf-8")
    print(f"Generated equal-height public/private stats SVGs for {USERNAME} in {OUTPUT_DIR}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
