#!/usr/bin/env python3
"""Generate modern black-and-white SVG profile skin cards for FM9447/FM9447."""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
USERNAME = os.environ.get("GITHUB_USERNAME", "FM9447")
TOKEN = os.environ.get("GITHUB_TOKEN", "")

MONO_FONT = "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, 'Liberation Mono', monospace"
SANS_FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"

# Monochrome palette (Refactoring UI dark-mode layered obsidian/zinc ramp)
C_BG = "#09090B"
C_SURFACE = "#111114"
C_ELEVATED = "#18181B"
C_BORDER = "#27272A"
C_BORDER_HI = "#3F3F46"
C_TEXT = "#FAFAFA"
C_TEXT_BODY = "#D4D4D8"
C_TEXT_MUTED = "#A1A1AA"
C_TEXT_DIM = "#71717A"
LANG_SHADES = ["#FAFAFA", "#D4D4D8", "#A1A1AA", "#71717A", "#52525B", "#3F3F46"]


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def fetch_github_data(username: str, token: str) -> dict:
    """Fetch profile, contribution calendar, and language totals via GraphQL."""
    if not token:
        return {}

    query = """
    query($login: String!) {
      user(login: $login) {
        login
        name
        followers { totalCount }
        contributionsCollection {
          totalCommitContributions
          totalPullRequestContributions
          totalIssueContributions
          restrictedContributionsCount
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                contributionCount
              }
            }
          }
        }
        repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
          totalCount
          nodes {
            name
            stargazerCount
            languages(first: 6, orderBy: {field: SIZE, direction: DESC}) {
              edges {
                size
                node { name }
              }
            }
          }
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"login": username}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "fm9447-profile-skin",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            data = json.loads(resp.read().decode())
            return data.get("data", {}).get("user") or {}
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        print(f"Warning: GitHub GraphQL fetch failed ({exc}); using fallback metrics.", file=sys.stderr)
        return {}


def compute_metrics(user_data: dict) -> dict:
    """Normalize fetched GraphQL data into deterministic card metrics."""
    cc = user_data.get("contributionsCollection") or {}
    cal = cc.get("contributionCalendar") or {}
    weeks = cal.get("weeks") or []
    weekly_totals = [
        sum(day.get("contributionCount", 0) for day in week.get("contributionDays", []))
        for week in weeks[-26:]
    ]
    if not weekly_totals:
        weekly_totals = [4, 7, 2, 9, 12, 6, 15, 8, 11, 14, 5, 18, 10, 7, 13, 19, 8, 12, 16, 9, 14, 21, 11, 15, 18, 12]

    repos = user_data.get("repositories") or {}
    repo_nodes = repos.get("nodes") or []
    lang_bytes: dict[str, int] = {}
    stars = 0
    for repo in repo_nodes:
        stars += int(repo.get("stargazerCount", 0))
        for edge in (repo.get("languages") or {}).get("edges") or []:
            name = (edge.get("node") or {}).get("name")
            size = int(edge.get("size", 0))
            if name and size > 0:
                lang_bytes[name] = lang_bytes.get(name, 0) + size

    total_bytes = sum(lang_bytes.values()) or 1
    sorted_langs = sorted(lang_bytes.items(), key=lambda x: x[1], reverse=True)
    top_langs = []
    if sorted_langs:
        for name, size in sorted_langs[:5]:
            top_langs.append((name, round((size / total_bytes) * 100, 1)))
        other_pct = round(max(0.0, 100.0 - sum(p for _, p in top_langs)), 1)
        if other_pct >= 0.5 and len(sorted_langs) > 5:
            top_langs.append(("Other", other_pct))
    else:
        top_langs = [
            ("Python", 36.0),
            ("JavaScript", 28.0),
            ("Dart", 22.0),
            ("TypeScript", 8.0),
            ("CSS / HTML", 6.0),
        ]

    return {
        "name": user_data.get("name") or "Faheem Musthafa P",
        "login": user_data.get("login") or USERNAME,
        "total_contributions": cal.get("totalContributions", 305),
        "commits": cc.get("totalCommitContributions", 281),
        "prs": cc.get("totalPullRequestContributions", 5),
        "public_repos": repos.get("totalCount", 12),
        "stars": stars,
        "followers": (user_data.get("followers") or {}).get("totalCount", 3),
        "weekly_totals": weekly_totals,
        "top_langs": top_langs,
        "updated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"),
    }


def render_hero_svg(metrics: dict) -> str:
    pills = ["UI & FRONTEND", "BACKEND APIS", "FLUTTER", "LOCAL LLMS / RAG", "LINUX & IOT"]
    pill_svgs = []
    x_cursor = 32
    for label in pills:
        width = len(label) * 7.6 + 24
        pill_svgs.append(
            f'<g transform="translate({x_cursor}, 152)">'
            f'<rect width="{width:.0f}" height="26" rx="5" fill="{C_ELEVATED}" stroke="{C_BORDER_HI}" stroke-width="1"/>'
            f'<text x="{width / 2:.1f}" y="17" text-anchor="middle" font-family="{MONO_FONT}" font-size="11" font-weight="600" fill="{C_TEXT_BODY}" letter-spacing="0.6">{esc(label)}</text>'
            f"</g>"
        )
        x_cursor += int(width) + 10

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 206" width="100%" role="img" aria-label="Faheem Musthafa P GitHub Profile Header">
  <defs>
    <pattern id="grid" width="24" height="24" patternUnits="userSpaceOnUse">
      <path d="M 24 0 L 0 0 0 24" fill="none" stroke="#18181B" stroke-width="1"/>
    </pattern>
  </defs>
  <rect x="0.5" y="0.5" width="879" height="205" rx="12" fill="{C_BG}" stroke="{C_BORDER}" stroke-width="1"/>
  <rect x="1" y="1" width="878" height="204" rx="11" fill="url(#grid)" opacity="0.65"/>

  <!-- Top terminal status bar -->
  <circle cx="36" cy="30" r="4" fill="{C_TEXT}"/>
  <text x="50" y="34" font-family="{MONO_FONT}" font-size="11" fill="{C_TEXT_DIM}" letter-spacing="1.2">FM9447 // PROFILE.SKIN · REC-BW</text>

  <g transform="translate(652, 17)">
    <rect width="196" height="24" rx="12" fill="{C_ELEVATED}" stroke="{C_BORDER_HI}" stroke-width="1"/>
    <circle cx="15" cy="12" r="3.5" fill="{C_TEXT}"/>
    <text x="27" y="16" font-family="{MONO_FONT}" font-size="10.5" font-weight="600" fill="{C_TEXT}" letter-spacing="0.5">OPEN TO ROLES &amp; COLLABS</text>
  </g>

  <line x1="32" y1="52" x2="848" y2="52" stroke="{C_BORDER}" stroke-width="1"/>

  <!-- Identity -->
  <text x="32" y="92" font-family="{SANS_FONT}" font-size="32" font-weight="700" fill="{C_TEXT}" letter-spacing="-0.8">{esc(metrics["name"])}</text>
  <text x="32" y="118" font-family="{SANS_FONT}" font-size="15" font-weight="500" fill="{C_TEXT_BODY}">Full-Stack, Mobile &amp; AI/LLMOps Engineer · UI/UX · Linux &amp; Hardware</text>
  <text x="32" y="139" font-family="{MONO_FONT}" font-size="12" fill="{C_TEXT_MUTED}">B.Tech CSE @ SIMAT  ·  μLearn Campus Lead  ·  Hac'KP 2026 Contributor  ·  Kerala, IN</text>

  {"".join(pill_svgs)}
</svg>
'''


def render_metrics_svg(metrics: dict) -> str:
    cards = [
        ("YEAR CONTRIBUTIONS", str(metrics["total_contributions"]), "commits, PRs & issues"),
        ("COMMITS / PRS", f"{metrics['commits']} / {metrics['prs']}", "active engineering cadence"),
        ("BUILDING NOW", "RideLink", "follow-up to Spot-Undoo"),
        ("COMMUNITY & HACKS", "Hac'KP '26", "SIMAT · μLearn · NCC CPL"),
    ]
    card_svgs = []
    card_w = 194
    gap = 12
    for idx, (label, val, sub) in enumerate(cards):
        x = 28 + idx * (card_w + gap)
        card_svgs.append(
            f'<g transform="translate({x}, 50)">'
            f'<rect width="{card_w}" height="82" rx="8" fill="{C_SURFACE}" stroke="{C_BORDER}" stroke-width="1"/>'
            f'<text x="14" y="22" font-family="{MONO_FONT}" font-size="10" fill="{C_TEXT_DIM}" letter-spacing="0.8">{esc(label)}</text>'
            f'<text x="14" y="51" font-family="{SANS_FONT}" font-size="22" font-weight="700" fill="{C_TEXT}" letter-spacing="-0.4">{esc(val)}</text>'
            f'<text x="14" y="70" font-family="{SANS_FONT}" font-size="11.5" fill="{C_TEXT_MUTED}">{esc(sub)}</text>'
            f"</g>"
        )

    # 26-week monochrome activity bar strip
    weekly = metrics["weekly_totals"]
    max_w = max(weekly) if max(weekly) > 0 else 1
    bars = []
    bar_area_x = 28
    bar_area_w = 824
    step = bar_area_w / len(weekly)
    bar_w = max(8, step - 4)
    for idx, val in enumerate(weekly):
        ratio = val / max_w
        h = max(3, round(ratio * 24))
        bx = bar_area_x + idx * step
        by = 172 - h
        fill = C_TEXT if ratio >= 0.7 else (C_TEXT_BODY if ratio >= 0.4 else (C_TEXT_DIM if ratio > 0 else C_ELEVATED))
        bars.append(f'<rect x="{bx:.1f}" y="{by}" width="{bar_w:.1f}" height="{h}" rx="2" fill="{fill}"/>')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 196" width="100%" role="img" aria-label="Recruiter Telemetry Snapshot">
  <rect x="0.5" y="0.5" width="879" height="195" rx="12" fill="{C_BG}" stroke="{C_BORDER}" stroke-width="1"/>

  <text x="28" y="31" font-family="{MONO_FONT}" font-size="11.5" font-weight="600" fill="{C_TEXT}" letter-spacing="1">RECRUITER SNAPSHOT</text>
  <text x="852" y="31" text-anchor="end" font-family="{MONO_FONT}" font-size="10.5" fill="{C_TEXT_DIM}">UPDATED {esc(metrics["updated_utc"])} UTC</text>

  {"".join(card_svgs)}

  <text x="28" y="150" font-family="{MONO_FONT}" font-size="10" fill="{C_TEXT_DIM}" letter-spacing="0.8">26-WEEK MOMENTUM</text>
  {"".join(bars)}
</svg>
'''


def render_languages_svg(metrics: dict) -> str:
    langs = metrics["top_langs"]
    bar_x = 28
    bar_w = 824
    segments = []
    cursor = float(bar_x)
    for idx, (name, pct) in enumerate(langs):
        seg_w = (pct / 100.0) * bar_w
        if idx == len(langs) - 1:
            seg_w = (bar_x + bar_w) - cursor
        if seg_w <= 0:
            continue
        color = LANG_SHADES[idx % len(LANG_SHADES)]
        segments.append(f'<rect x="{cursor:.1f}" y="54" width="{seg_w:.1f}" height="10" fill="{color}"/>')
        cursor += seg_w

    legend_items = []
    for idx, (name, pct) in enumerate(langs):
        col = idx % 3
        row = idx // 3
        lx = 28 + col * 280
        ly = 92 + row * 28
        color = LANG_SHADES[idx % len(LANG_SHADES)]
        legend_items.append(
            f'<g transform="translate({lx}, {ly})">'
            f'<rect x="0" y="-9" width="10" height="10" rx="2" fill="{color}"/>'
            f'<text x="18" y="0" font-family="{SANS_FONT}" font-size="13" font-weight="600" fill="{C_TEXT_BODY}">{esc(name)}</text>'
            f'<text x="235" y="0" text-anchor="end" font-family="{MONO_FONT}" font-size="12" fill="{C_TEXT_MUTED}">{pct:.1f}%</text>'
            f"</g>"
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 144" width="100%" role="img" aria-label="Language Breakdown">
  <rect x="0.5" y="0.5" width="879" height="143" rx="12" fill="{C_BG}" stroke="{C_BORDER}" stroke-width="1"/>
  <text x="28" y="32" font-family="{MONO_FONT}" font-size="11.5" font-weight="600" fill="{C_TEXT}" letter-spacing="1">PUBLIC CODEBASE LANGUAGES</text>
  <text x="852" y="32" text-anchor="end" font-family="{MONO_FONT}" font-size="10.5" fill="{C_TEXT_DIM}">{metrics["public_repos"]} PUBLIC REPOS (NON-FORK)</text>

  <clipPath id="bar-clip">
    <rect x="{bar_x}" y="54" width="{bar_w}" height="10" rx="5"/>
  </clipPath>
  <g clip-path="url(#bar-clip)">
    <rect x="{bar_x}" y="54" width="{bar_w}" height="10" fill="{C_ELEVATED}"/>
    {"".join(segments)}
  </g>

  {"".join(legend_items)}
</svg>
'''


def main() -> int:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    user_data = fetch_github_data(USERNAME, TOKEN)
    metrics = compute_metrics(user_data)

    (ASSETS_DIR / "hero.svg").write_text(render_hero_svg(metrics), encoding="utf-8")
    (ASSETS_DIR / "metrics.svg").write_text(render_metrics_svg(metrics), encoding="utf-8")
    (ASSETS_DIR / "languages.svg").write_text(render_languages_svg(metrics), encoding="utf-8")
    print("Generated monochrome SVG skin assets in", ASSETS_DIR)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
