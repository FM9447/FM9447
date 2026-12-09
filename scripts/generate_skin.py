#!/usr/bin/env python3
"""Generate modern monochrome Pixel-Game + Matrix SVG profile skin cards for FM9447."""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import random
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

# Monochrome CRT / Pixel Game palette (pure dark void + crisp zinc/white)
C_VOID = "#050507"
C_BG = "#0A0A0D"
C_SURFACE = "#111116"
C_ELEVATED = "#18181F"
C_BORDER = "#27272A"
C_BORDER_HI = "#52525B"
C_TEXT = "#FAFAFA"
C_TEXT_BODY = "#D4D4D8"
C_TEXT_MUTED = "#A1A1AA"
C_TEXT_DIM = "#71717A"
LANG_SHADES = ["#FAFAFA", "#D4D4D8", "#A1A1AA", "#71717A", "#52525B", "#3F3F46"]

# 12x12 8-bit cyber-visor developer sprite ('.' = empty, 'W' = white, 'G' = gray, 'D' = dim)
PIXEL_SPRITE = [
    "....WWWW....",
    "..WWWWWWWW..",
    ".WWDDDDDDWW.",
    ".WDWWWWWWWD.",
    ".WDW.WW.WWD.",
    ".WDWWWWWWWD.",
    "..WDDDDDDW..",
    "...WWWWWW...",
    "..WWGGGGWW..",
    ".WWGWWWWGWW.",
    ".W..WWWW..W.",
    "...WW..WW...",
]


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
            ("JavaScript", 59.7),
            ("Python", 21.0),
            ("Dart", 6.8),
            ("TypeScript", 5.7),
            ("CSS", 2.8),
            ("Other", 4.0),
        ]

    return {
        "name": user_data.get("name") or "Faheem Musthafa P",
        "login": user_data.get("login") or USERNAME,
        "total_contributions": cal.get("totalContributions", 305),
        "commits": cc.get("totalCommitContributions", 281),
        "prs": cc.get("totalPullRequestContributions", 5),
        "public_repos": repos.get("totalCount", 7),
        "stars": stars,
        "followers": (user_data.get("followers") or {}).get("totalCount", 3),
        "weekly_totals": weekly_totals,
        "top_langs": top_langs,
        "updated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"),
    }


def pixel_corners(w: int, h: int, size: int = 10, color: str = C_TEXT) -> str:
    """Render crisp 8-bit L-shaped corner brackets."""
    return (
        f'<path d="M 4 {4 + size} L 4 4 L {4 + size} 4" fill="none" stroke="{color}" stroke-width="2"/>'
        f'<path d="M {w - 4 - size} 4 L {w - 4} 4 L {w - 4} {4 + size}" fill="none" stroke="{color}" stroke-width="2"/>'
        f'<path d="M 4 {h - 4 - size} L 4 {h - 4} L {4 + size} {h - 4}" fill="none" stroke="{color}" stroke-width="2"/>'
        f'<path d="M {w - 4 - size} {h - 4} L {w - 4} {h - 4} L {w - 4} {h - 4 - size}" fill="none" stroke="{color}" stroke-width="2"/>'
    )


def render_matrix_rain(width: int, height: int, seed: int = 9447) -> str:
    """Deterministic monochrome Matrix rain glyph columns."""
    rng = random.Random(seed)
    glyphs = list("01アイウエオカキクケコサシスセソタチツテトナニヌネノFM9447")
    elems = []
    for col_x in range(18, width - 16, 26):
        col_len = rng.randint(5, 11)
        start_y = rng.randint(14, 60)
        for row_idx in range(col_len):
            y = start_y + row_idx * 16
            if y > height - 10:
                break
            ch = rng.choice(glyphs)
            is_head = row_idx == col_len - 1
            opacity = 0.24 if is_head else round(0.05 + (row_idx / max(col_len, 1)) * 0.11, 2)
            fill = C_TEXT_MUTED if is_head else C_BORDER_HI
            elems.append(
                f'<text x="{col_x}" y="{y}" font-family="{MONO_FONT}" font-size="11" '
                f'fill="{fill}" opacity="{opacity}">{esc(ch)}</text>'
            )
    return "".join(elems)


def render_sprite(ox: int, oy: int, px: int = 7) -> str:
    """Render an 8-bit pixel character sprite inside a dark HUD frame."""
    palette = {"W": C_TEXT, "G": C_TEXT_MUTED, "D": C_ELEVATED}
    rects = [
        f'<rect x="{ox - 10}" y="{oy - 10}" width="{12 * px + 20}" height="{12 * px + 20}" fill="{C_SURFACE}" stroke="{C_BORDER_HI}" stroke-width="1.5"/>',
    ]
    for r, row in enumerate(PIXEL_SPRITE):
        for c, ch in enumerate(row):
            if ch in palette:
                rects.append(
                    f'<rect x="{ox + c * px}" y="{oy + r * px}" width="{px}" height="{px}" fill="{palette[ch]}"/>'
                )
    return "".join(rects)


def render_segmented_bar(x: int, y: int, segments: int, filled: int, seg_w: int = 12, seg_h: int = 10, gap: int = 3) -> str:
    """Render an 8-bit RPG segmented progress bar."""
    out = []
    for i in range(segments):
        fill = C_TEXT if i < filled else C_ELEVATED
        stroke = C_TEXT if i < filled else C_BORDER
        out.append(
            f'<rect x="{x + i * (seg_w + gap)}" y="{y}" width="{seg_w}" height="{seg_h}" fill="{fill}" stroke="{stroke}" stroke-width="1"/>'
        )
    return "".join(out)


def render_hero_svg(metrics: dict) -> str:
    pills = ["[UI/UX]", "[BACKEND]", "[MOBILE]", "[AI/LLM]", "[LINUX]", "[IOT]"]
    pill_svgs = []
    x_cursor = 152
    for label in pills:
        width = len(label) * 7.6 + 18
        pill_svgs.append(
            f'<g transform="translate({x_cursor}, 182)">'
            f'<rect width="{width:.0f}" height="24" fill="{C_ELEVATED}" stroke="{C_BORDER_HI}" stroke-width="1"/>'
            f'<text x="{width / 2:.1f}" y="16" text-anchor="middle" font-family="{MONO_FONT}" font-size="11" font-weight="600" fill="{C_TEXT_BODY}">{esc(label)}</text>'
            f"</g>"
        )
        x_cursor += int(width) + 8

    # Level / XP bar based on contribution count
    xp_pct = min(100, round((metrics["total_contributions"] % 100) or 85))
    xp_filled = max(2, round((xp_pct / 100) * 14))

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 232" width="100%" role="img" aria-label="Faheem Musthafa P Pixel Matrix Profile Header">
  <defs>
    <pattern id="scanlines" width="4" height="4" patternUnits="userSpaceOnUse">
      <line x1="0" y1="0" x2="4" y2="0" stroke="#000000" stroke-width="1.5" opacity="0.28"/>
    </pattern>
  </defs>

  <!-- CRT Void & Frame -->
  <rect x="1" y="1" width="878" height="230" fill="{C_VOID}" stroke="{C_BORDER}" stroke-width="1.5"/>
  {render_matrix_rain(880, 232)}
  <rect x="1" y="1" width="878" height="230" fill="url(#scanlines)"/>
  {pixel_corners(880, 232, 12, C_TEXT)}

  <!-- Top Arcade / Terminal HUD Bar -->
  <rect x="2" y="2" width="876" height="32" fill="{C_SURFACE}" opacity="0.92"/>
  <line x1="2" y1="34" x2="878" y2="34" stroke="{C_BORDER}" stroke-width="1"/>
  <rect x="18" y="13" width="8" height="8" fill="{C_TEXT}"/>
  <text x="34" y="22" font-family="{MONO_FONT}" font-size="11.5" font-weight="700" fill="{C_TEXT}" letter-spacing="1.2">PLAYER_01 // FM9447.EXE</text>

  <g transform="translate(626, 7)">
    <rect width="234" height="22" fill="{C_ELEVATED}" stroke="{C_TEXT_BODY}" stroke-width="1"/>
    <rect x="8" y="7" width="8" height="8" fill="{C_TEXT}"/>
    <text x="23" y="15" font-family="{MONO_FONT}" font-size="10.5" font-weight="700" fill="{C_TEXT}" letter-spacing="0.6">STATUS: ONLINE · OPEN TO WORK</text>
  </g>

  <!-- Left Pixel Avatar -->
  {render_sprite(38, 66, 7)}
  <text x="80" y="176" text-anchor="middle" font-family="{MONO_FONT}" font-size="10" font-weight="700" fill="{C_TEXT_MUTED}">LVL.21 DEV</text>

  <!-- Main Player HUD -->
  <text x="152" y="78" font-family="{MONO_FONT}" font-size="11" fill="{C_TEXT_DIM}" letter-spacing="1.2">&gt; CLASS: FULL-STACK · MOBILE · AI/LLMOPS · LINUX</text>
  <text x="152" y="112" font-family="{SANS_FONT}" font-size="32" font-weight="800" fill="{C_TEXT}" letter-spacing="-0.6">{esc(metrics["name"].upper())}</text>
  <text x="152" y="136" font-family="{MONO_FONT}" font-size="12" fill="{C_TEXT_BODY}">GUILD: SIMAT B.Tech CSE  |  μLearn Campus Lead  |  Hac'KP '26  |  NCC CPL</text>

  <!-- RPG XP Bar -->
  <text x="152" y="164" font-family="{MONO_FONT}" font-size="11" font-weight="700" fill="{C_TEXT_MUTED}">XP</text>
  {render_segmented_bar(176, 154, 14, xp_filled, seg_w=11, seg_h=11, gap=3)}
  <text x="380" y="164" font-family="{MONO_FONT}" font-size="11" fill="{C_TEXT_DIM}">{metrics["total_contributions"]} CONTRIBS / YR</text>

  {"".join(pill_svgs)}
</svg>
'''


def render_metrics_svg(metrics: dict) -> str:
    cards = [
        ("EXP // YEAR", str(metrics["total_contributions"]), "total contributions", 10),
        ("STR // CODE", f"{metrics['commits']}c · {metrics['prs']}pr", "commits & pull reqs", 9),
        ("QUEST // NOW", "RideLink", "active flagship build", 7),
        ("PIN // LIVE", "Spot-Undoo", "AI travel planner", 10),
    ]
    card_svgs = []
    card_w = 196
    gap = 14
    for idx, (label, val, sub, bar_fill) in enumerate(cards):
        x = 26 + idx * (card_w + gap)
        card_svgs.append(
            f'<g transform="translate({x}, 48)">'
            f'<rect width="{card_w}" height="96" fill="{C_SURFACE}" stroke="{C_BORDER_HI}" stroke-width="1"/>'
            f'<rect x="0" y="0" width="4" height="96" fill="{C_TEXT}"/>'
            f'<text x="14" y="21" font-family="{MONO_FONT}" font-size="10.5" font-weight="700" fill="{C_TEXT_DIM}" letter-spacing="0.8">{esc(label)}</text>'
            f'<text x="14" y="50" font-family="{MONO_FONT}" font-size="21" font-weight="800" fill="{C_TEXT}">{esc(val)}</text>'
            f'<text x="14" y="69" font-family="{SANS_FONT}" font-size="11.5" fill="{C_TEXT_MUTED}">{esc(sub)}</text>'
            f'{render_segmented_bar(14, 78, 10, bar_fill, seg_w=13, seg_h=7, gap=3)}'
            f"</g>"
        )

    # 26-week stacked 8-bit pixel block equalizer
    weekly = metrics["weekly_totals"]
    max_w = max(weekly) if max(weekly) > 0 else 1
    blocks = []
    area_x = 26
    step = 828 / len(weekly)
    blk_w = max(8, int(step) - 6)
    max_rows = 5
    for idx, val in enumerate(weekly):
        rows = max(1 if val > 0 else 0, round((val / max_w) * max_rows))
        bx = area_x + idx * step
        for r in range(max_rows):
            by = 194 - (r + 1) * 7
            active = r < rows
            fill = C_TEXT if (active and r >= 3) else (C_TEXT_BODY if (active and r >= 1) else (C_TEXT_DIM if active else C_ELEVATED))
            blocks.append(f'<rect x="{bx:.1f}" y="{by}" width="{blk_w}" height="5" fill="{fill}"/>')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 214" width="100%" role="img" aria-label="Pixel RPG Telemetry &amp; Quest Log">
  <rect x="1" y="1" width="878" height="212" fill="{C_BG}" stroke="{C_BORDER}" stroke-width="1.5"/>
  {pixel_corners(880, 214, 10, C_TEXT_MUTED)}

  <text x="26" y="30" font-family="{MONO_FONT}" font-size="12" font-weight="700" fill="{C_TEXT}" letter-spacing="1">&gt;&gt; SYSTEM.TELEMETRY // QUEST_LOG</text>
  <text x="854" y="30" text-anchor="end" font-family="{MONO_FONT}" font-size="10.5" fill="{C_TEXT_DIM}">SYNC {esc(metrics["updated_utc"])} UTC</text>

  {"".join(card_svgs)}

  <text x="26" y="156" font-family="{MONO_FONT}" font-size="10" fill="{C_TEXT_DIM}" letter-spacing="0.8">26-WEEK PIXEL ACTIVITY MATRIX</text>
  {"".join(blocks)}
</svg>
'''


def render_languages_svg(metrics: dict) -> str:
    langs = metrics["top_langs"]
    bar_x = 26
    total_blocks = 56
    seg_w = 12
    gap = 2.8
    block_elems = []

    # Map percentages into discrete 8-bit blocks
    counts = [max(1, round((pct / 100.0) * total_blocks)) for _, pct in langs]
    diff = sum(counts) - total_blocks
    if diff != 0 and counts:
        counts[0] = max(1, counts[0] - diff)

    blk_idx = 0
    for lang_idx, cnt in enumerate(counts):
        color = LANG_SHADES[lang_idx % len(LANG_SHADES)]
        for _ in range(cnt):
            if blk_idx >= total_blocks:
                break
            bx = bar_x + blk_idx * (seg_w + gap)
            block_elems.append(f'<rect x="{bx:.1f}" y="50" width="{seg_w}" height="14" fill="{color}"/>')
            blk_idx += 1

    legend_items = []
    for idx, (name, pct) in enumerate(langs):
        col = idx % 3
        row = idx // 3
        lx = 26 + col * 282
        ly = 96 + row * 28
        color = LANG_SHADES[idx % len(LANG_SHADES)]
        legend_items.append(
            f'<g transform="translate({lx}, {ly})">'
            f'<rect x="0" y="-10" width="10" height="10" fill="{color}" stroke="{C_BORDER_HI}" stroke-width="1"/>'
            f'<text x="18" y="0" font-family="{MONO_FONT}" font-size="12.5" font-weight="700" fill="{C_TEXT_BODY}">{esc(name)}</text>'
            f'<text x="242" y="0" text-anchor="end" font-family="{MONO_FONT}" font-size="12" fill="{C_TEXT_MUTED}">{pct:.1f}%</text>'
            f"</g>"
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 150" width="100%" role="img" aria-label="Pixel Inventory Codebase Languages">
  <rect x="1" y="1" width="878" height="148" fill="{C_BG}" stroke="{C_BORDER}" stroke-width="1.5"/>
  {pixel_corners(880, 150, 10, C_TEXT_MUTED)}

  <text x="26" y="30" font-family="{MONO_FONT}" font-size="12" font-weight="700" fill="{C_TEXT}" letter-spacing="1">&gt;&gt; INVENTORY // CODEBASE_LOADOUT</text>
  <text x="854" y="30" text-anchor="end" font-family="{MONO_FONT}" font-size="10.5" fill="{C_TEXT_DIM}">{metrics["public_repos"]} PUBLIC REPOS (NON-FORK)</text>

  {"".join(block_elems)}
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
    print("Generated monochrome Pixel/Matrix SVG skin assets in", ASSETS_DIR)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
