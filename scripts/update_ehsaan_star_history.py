#!/usr/bin/env python3
"""Generate theme-aware EHSAAN Studio star charts with a September 2026 history."""
import datetime as dt
import html
import json
import os
import urllib.request
from collections import Counter
from pathlib import Path

PRODUCTS = [
    ("EhsaanPlay", "ehsaanullah0/ehsaanplay", "#ef5350"),
    ("EHSAAN QR", "ehsaanullah0/ehsaanqr", "#e6a817"),
    ("EHSAAN Flow", "ehsaanullah0/ehsaanflow", "#4285f4"),
    ("EHSAAN Compress", "ehsaanullah0/ehsaancompress", "#9b6bdb"),
]
START_DATE = dt.date(2026, 9, 1)
HISTORY = Path("assets/star-history/history.json")
OUT = Path("assets/star-history")
WIDTH, HEIGHT = 1100, 560
LEFT, RIGHT, TOP, BOTTOM = 92, 52, 170, 86


def api_json(url, accept="application/vnd.github+json"):
    request = urllib.request.Request(url, headers={
        "Accept": accept,
        "User-Agent": "ehsaan-studio-star-history",
    })
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def get_star_data(full_name):
    """Return current count and current stargazers' original star timestamps."""
    repo = api_json(f"https://api.github.com/repos/{full_name}")
    count = int(repo["stargazers_count"])
    dates = []
    page = 1
    while True:
        batch = api_json(
            f"https://api.github.com/repos/{full_name}/stargazers?per_page=100&page={page}",
            "application/vnd.github.star+json",
        )
        if not batch:
            break
        for item in batch:
            timestamp = item.get("starred_at")
            if timestamp:
                dates.append(dt.datetime.fromisoformat(timestamp.replace("Z", "+00:00")).date())
        if len(batch) < 100:
            break
        page += 1
    return count, dates


def reconstruct_history(today, star_data):
    """Rebuild daily counts from current stargazer timestamps.

    GitHub exposes timestamps for current stars, not removed stars. The baseline
    is calibrated to today's public total, so the final point always matches it.
    """
    days = (today - START_DATE).days
    dates = [START_DATE + dt.timedelta(days=i) for i in range(days + 1)]
    snapshots = []
    for label, repo, _ in PRODUCTS:
        current_count, star_dates = star_data[repo]
        since_start = Counter(d for d in star_dates if START_DATE <= d <= today)
        baseline = max(0, current_count - sum(since_start.values()))
        running = baseline
        counts = []
        for day in dates:
            running += since_start.get(day, 0)
            counts.append(running)
        # Keep the final plotted point aligned with the live repository count.
        if counts:
            counts[-1] = current_count
        snapshots.append((repo, counts))
    return [
        {"date": day.isoformat(), "counts": {repo: values[i] for repo, values in snapshots}}
        for i, day in enumerate(dates)
    ]


def build_svg(history, theme):
    dark = theme == "dark"
    bg, card = ("#111315", "#1d2023") if dark else ("#f7f7f4", "#ffffff")
    fg, muted, grid = ("#f4f1ec", "#b7b2aa", "#393c3f") if dark else ("#242424", "#6b6862", "#e6e3dd")
    today = dt.date.today().isoformat()
    points = history[-120:]
    if not points:
        points = [{"date": today, "counts": {repo: 0 for _, repo, _ in PRODUCTS}}]
    total = sum(points[-1]["counts"].get(repo, 0) for _, repo, _ in PRODUCTS)
    max_value = max([1] + [p["counts"].get(repo, 0) for p in points for _, repo, _ in PRODUCTS])
    step = max(1, (max_value + 4) // 5)
    y_max = step * 5
    plot_w, plot_h = WIDTH - LEFT - RIGHT, HEIGHT - TOP - BOTTOM

    def x(i):
        return LEFT + (i / max(1, len(points)-1)) * plot_w

    def y(v):
        return TOP + plot_h - (v / y_max) * plot_h

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="EHSAAN Studio GitHub star history">',
        f'<rect width="{WIDTH}" height="{HEIGHT}" rx="30" fill="{bg}"/>',
        f'<rect x="12" y="12" width="{WIDTH-24}" height="{HEIGHT-24}" rx="26" fill="{card}"/>',
        f'<text x="58" y="66" fill="{fg}" font-family="Inter,Arial,sans-serif" font-size="32" font-weight="750">EHSAAN STUDIO</text>',
        f'<text x="60" y="96" fill="{muted}" font-family="Inter,Arial,sans-serif" font-size="15">Daily cumulative history · since Sep 2026</text>',
        f'<text x="{WIDTH-58}" y="68" text-anchor="end" fill="{fg}" font-family="Inter,Arial,sans-serif" font-size="42" font-weight="750">{total:,}</text>',
        f'<text x="{WIDTH-58}" y="96" text-anchor="end" fill="{muted}" font-family="Inter,Arial,sans-serif" font-size="14">TOTAL STARS</text>',
    ]
    for i, (label, repo, color) in enumerate(PRODUCTS):
        col, row = i % 2, i // 2
        lx, ly = 62 + col * 310, 130 + row * 27
        count = points[-1]["counts"].get(repo, 0)
        parts += [
            f'<rect x="{lx}" y="{ly-9}" width="22" height="8" rx="4" fill="{color}"/>',
            f'<text x="{lx+32}" y="{ly}" fill="{fg}" font-family="Inter,Arial,sans-serif" font-size="14">{html.escape(label)} · {count:,}</text>',
        ]
    for tick in range(6):
        value = step * tick
        yy = y(value)
        parts += [
            f'<line x1="{LEFT}" y1="{yy:.1f}" x2="{WIDTH-RIGHT}" y2="{yy:.1f}" stroke="{grid}"/>',
            f'<text x="{LEFT-16}" y="{yy+5:.1f}" text-anchor="end" fill="{muted}" font-family="Inter,Arial,sans-serif" font-size="13">{value:,}</text>',
        ]
    label_indices = sorted(set([0, len(points)//3, (2*len(points))//3, len(points)-1]))
    for i in label_indices:
        month = int(points[i]["date"][5:7])
        year = points[i]["date"][2:4]
        label = dt.date(2000, month, 1).strftime("%b") + " '" + year
        parts.append(f'<text x="{x(i):.1f}" y="{HEIGHT-40}" text-anchor="middle" fill="{muted}" font-family="Inter,Arial,sans-serif" font-size="13">{label}</text>')
    for label, repo, color in PRODUCTS:
        values = [p["counts"].get(repo, 0) for p in points]
        coords = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(values))
        parts.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>')
        parts.append(f'<circle cx="{x(len(values)-1):.1f}" cy="{y(values[-1]):.1f}" r="7" fill="{color}" stroke="{card}" stroke-width="3"/>')
    parts += [
        f'<text x="{WIDTH-RIGHT}" y="{HEIGHT-18}" text-anchor="end" fill="{muted}" font-family="Inter,Arial,sans-serif" font-size="12">Updated {today} · historical daily estimates from GitHub star timestamps</text>',
        '</svg>',
    ]
    return "\n".join(parts)


def main():
    today = dt.date.today()
    star_data = {}
    for _, repo, _ in PRODUCTS:
        count, dates = get_star_data(repo)
        star_data[repo] = (count, dates)
    history = reconstruct_history(today, star_data)
    HISTORY.parent.mkdir(parents=True, exist_ok=True)
    HISTORY.write_text(json.dumps(history, indent=2) + "\n", encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    for theme in ("light", "dark"):
        (OUT / f"ehsaan-studio-stars-{theme}.svg").write_text(build_svg(history, theme), encoding="utf-8")
    print("Current star counts: " + ", ".join(f"{repo}: {data[0]}" for repo, data in star_data.items()))
    print(f"Generated {len(history)} daily points from {START_DATE.isoformat()} through {today.isoformat()}.")
    print("Historical curve uses timestamps for current stars; past unstars are not exposed by GitHub.")


if __name__ == "__main__":
    main()
