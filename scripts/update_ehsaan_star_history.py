#!/usr/bin/env python3
"""Generate theme-aware EHSAAN Studio star charts from public repository counts."""
import datetime as dt
import html
import json
import urllib.request
from pathlib import Path

PRODUCTS = [
    ("EhsaanPlay", "ehsaanullah0/ehsaanplay", "#ef5350"),
    ("EHSAAN QR", "ehsaanullah0/ehsaanqr", "#e6a817"),
    ("EHSAAN Flow", "ehsaanullah0/ehsaanflow", "#4285f4"),
    ("EHSAAN Compress", "ehsaanullah0/ehsaancompress", "#9b6bdb"),
]
HISTORY = Path("assets/star-history/history.json")
OUT = Path("assets/star-history")
WIDTH, HEIGHT = 1100, 560
LEFT, RIGHT, TOP, BOTTOM = 92, 52, 170, 86


def get_star_count(full_name):
    url = f"https://api.github.com/repos/{full_name}"
    request = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "ehsaan-studio-star-history",
    })
    with urllib.request.urlopen(request, timeout=30) as response:
        return int(json.load(response)["stargazers_count"])


def build_svg(history, theme):
    dark = theme == "dark"
    bg, card = ("#111315", "#1d2023") if dark else ("#f7f7f4", "#ffffff")
    fg, muted, grid = ("#f4f1ec", "#b7b2aa", "#393c3f") if dark else ("#242424", "#6b6862", "#e6e3dd")
    today = dt.date.today().isoformat()
    points = history[-90:]
    if not points:
        points = [{"date": today, "counts": {name: 0 for name, _, _ in PRODUCTS}}]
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
        f'<text x="60" y="96" fill="{muted}" font-family="Inter,Arial,sans-serif" font-size="15">GitHub stars across all products</text>',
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
    for i in sorted(set([0, len(points)//2, len(points)-1])):
        label = points[i]["date"][2:7] if len(points[i]["date"]) >= 7 else points[i]["date"]
        parts.append(f'<text x="{x(i):.1f}" y="{HEIGHT-40}" text-anchor="middle" fill="{muted}" font-family="Inter,Arial,sans-serif" font-size="13">{label}</text>')
    for label, repo, color in PRODUCTS:
        values = [p["counts"].get(repo, 0) for p in points]
        coords = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(values))
        parts.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>')
        parts.append(f'<circle cx="{x(len(values)-1):.1f}" cy="{y(values[-1]):.1f}" r="7" fill="{color}" stroke="{card}" stroke-width="3"/>')
    parts += [
        f'<text x="{WIDTH-RIGHT}" y="{HEIGHT-18}" text-anchor="end" fill="{muted}" font-family="Inter,Arial,sans-serif" font-size="12">Updated {today} · sampled hourly</text>',
        '</svg>',
    ]
    return "\n".join(parts)


def main():
    today = dt.date.today().isoformat()
    counts = {repo: get_star_count(repo) for _, repo, _ in PRODUCTS}
    HISTORY.parent.mkdir(parents=True, exist_ok=True)
    history = json.loads(HISTORY.read_text()) if HISTORY.exists() else []
    snapshot = {"date": today, "counts": counts}
    if history and history[-1]["date"] == today:
        history[-1] = snapshot
    else:
        history.append(snapshot)
    HISTORY.write_text(json.dumps(history, indent=2) + "\n", encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    for theme in ("light", "dark"):
        (OUT / f"ehsaan-studio-stars-{theme}.svg").write_text(build_svg(history, theme), encoding="utf-8")
    print("Current star counts: " + ", ".join(f"{k}: {v}" for k, v in counts.items()))
    print(f"Saved {len(history)} daily history snapshots and generated both theme SVGs.")


if __name__ == "__main__":
    main()
