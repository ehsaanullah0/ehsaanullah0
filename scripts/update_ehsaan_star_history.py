#!/usr/bin/env python3
"""Build theme-aware combined GitHub star-history SVGs for EHSAAN Studio."""
from __future__ import annotations

import datetime as dt
import html
import json
import os
import urllib.error
import urllib.request
from collections import defaultdict
from pathlib import Path

REPOSITORIES = [
    ("EhsaanPlay", "ehsaanullah0/ehsaanplay", "#ef5350"),
    ("EHSAAN QR", "ehsaanullah0/ehsaanqr", "#e6a817"),
    ("EHSAAN Flow", "ehsaanullah0/ehsaanflow", "#4285f4"),
    ("EHSAAN Compress", "ehsaanullah0/ehsaancompress", "#9b6bdb"),
]
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = Path("assets/star-history")
WIDTH, HEIGHT = 1100, 560
LEFT, RIGHT, TOP, BOTTOM = 92, 52, 174, 94
PLOT_W, PLOT_H = WIDTH - LEFT - RIGHT, HEIGHT - TOP - BOTTOM


def github_json(url: str):
    headers = {
        "Accept": "application/vnd.github.star+json",
        "User-Agent": "ehsaan-studio-star-history",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response), response.headers.get("Link", "")


def get_stars(full_name: str):
    stars = []
    page = 1
    while True:
        url = f"https://api.github.com/repos/{full_name}/stargazers?per_page=100&page={page}"
        batch, link = github_json(url)
        if not isinstance(batch, list):
            raise RuntimeError(f"Unexpected GitHub response for {full_name}: {batch}")
        stars.extend(
            item.get("starred_at")
            for item in batch
            if isinstance(item, dict) and item.get("starred_at")
        )
        if 'rel="next"' not in link or not batch:
            break
        page += 1
    return [dt.datetime.fromisoformat(value.replace("Z", "+00:00")).date() for value in stars]


def esc(value):
    return html.escape(str(value), quote=True)


def make_svg(records, theme):
    dark = theme == "dark"
    bg = "#111315" if dark else "#f7f7f4"
    card = "#1d2023" if dark else "#ffffff"
    text = "#f4f1ec" if dark else "#242424"
    muted = "#b7b2aa" if dark else "#6b6862"
    grid = "#393c3f" if dark else "#e6e3dd"
    panel = "#292c30" if dark else "#f0eee9"

    today = dt.date.today()
    first = min((min(v) for _, _, _, v in records if v), default=today)
    start_month = dt.date(first.year, first.month, 1)
    end_month = dt.date(today.year, today.month, 1)
    months = []
    cursor = start_month
    while cursor <= end_month:
        months.append(cursor)
        cursor = dt.date(cursor.year + (cursor.month == 12), cursor.month % 12 + 1, 1)
    if len(months) == 1:
        months.append(dt.date(months[0].year + (months[0].month == 12), months[0].month % 12 + 1, 1))

    series = []
    maximum = 1
    total = 0
    for label, full_name, color, dates in records:
        counts_by_month = defaultdict(int)
        for day in dates:
            counts_by_month[(day.year, day.month)] += 1
        cumulative = []
        running = 0
        for month in months:
            running += counts_by_month[(month.year, month.month)]
            cumulative.append(running)
        total += len(dates)
        maximum = max(maximum, cumulative[-1] if cumulative else 0)
        series.append((label, color, cumulative, len(dates)))

    nice_max = max(5, ((maximum + 4) // 5) * 5)
    # Keep chart readable when all four products have only a few stars.
    if nice_max > 100:
        step = max(1, round(nice_max / 5 / 10) * 10)
    else:
        step = max(1, (nice_max + 4) // 5)
    y_max = step * 5

    def x_pos(index):
        return LEFT + (index / max(1, len(months) - 1)) * PLOT_W

    def y_pos(value):
        return TOP + PLOT_H - (value / y_max) * PLOT_H

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="EHSAAN Studio GitHub star history">',
        f'<rect width="{WIDTH}" height="{HEIGHT}" rx="30" fill="{bg}"/>',
        f'<rect x="12" y="12" width="{WIDTH-24}" height="{HEIGHT-24}" rx="26" fill="{card}"/>',
        f'<text x="58" y="70" fill="{text}" font-family="Inter,Arial,sans-serif" font-size="32" font-weight="750">EHSAAN STUDIO</text>',
        f'<text x="60" y="101" fill="{muted}" font-family="Inter,Arial,sans-serif" font-size="15">GitHub stars across all products</text>',
        f'<text x="{WIDTH-58}" y="72" text-anchor="end" fill="{text}" font-family="Inter,Arial,sans-serif" font-size="42" font-weight="750">{total:,}</text>',
        f'<text x="{WIDTH-58}" y="101" text-anchor="end" fill="{muted}" font-family="Inter,Arial,sans-serif" font-size="14">TOTAL STARS</text>',
    ]

    # Legend: two rows, two columns.
    for i, (label, color, _, count) in enumerate(series):
        col, row = i % 2, i // 2
        lx, ly = 62 + col * 300, 137 + row * 28
        parts.append(f'<rect x="{lx}" y="{ly-10}" width="22" height="8" rx="4" fill="{color}"/>')
        parts.append(f'<text x="{lx+32}" y="{ly}" fill="{text}" font-family="Inter,Arial,sans-serif" font-size="14">{esc(label)} · {count:,}</text>')

    for tick in range(6):
        value = step * tick
        yy = y_pos(value)
        parts.append(f'<line x1="{LEFT}" y1="{yy:.1f}" x2="{WIDTH-RIGHT}" y2="{yy:.1f}" stroke="{grid}" stroke-width="1"/>')
        parts.append(f'<text x="{LEFT-18}" y="{yy+5:.1f}" text-anchor="end" fill="{muted}" font-family="Inter,Arial,sans-serif" font-size="13">{value:,}</text>')

    tick_indices = sorted(set(round(i * (len(months)-1) / min(6, len(months)-1)) for i in range(min(6, len(months)-1)+1)))
    for index in tick_indices:
        month = months[index]
        label = month.strftime("%b '%y")
        xx = x_pos(index)
        parts.append(f'<text x="{xx:.1f}" y="{TOP+PLOT_H+34}" text-anchor="middle" fill="{muted}" font-family="Inter,Arial,sans-serif" font-size="13">{label}</text>')

    for label, color, values, _ in series:
        points = " ".join(f"{x_pos(i):.1f},{y_pos(v):.1f}" for i, v in enumerate(values))
        parts.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>')
        if values:
            xx, yy = x_pos(len(values)-1), y_pos(values[-1])
            parts.append(f'<circle cx="{xx:.1f}" cy="{yy:.1f}" r="7" fill="{color}" stroke="{card}" stroke-width="3"/>')

    parts.extend([
        f'<text x="{WIDTH-RIGHT}" y="{HEIGHT-32}" text-anchor="end" fill="{muted}" font-family="Inter,Arial,sans-serif" font-size="12">Updated automatically · {today.strftime("%d %b %Y")}</text>',
        '</svg>',
    ])
    return "\n".join(parts)


def main():
    records = []
    for label, full_name, color in REPOSITORIES:
        dates = get_stars(full_name)
        records.append((label, full_name, color, dates))
        print(f"{full_name}: {len(dates)} stars")
    OUT.mkdir(parents=True, exist_ok=True)
    for theme in ("light", "dark"):
        path = OUT / f"ehsaan-studio-stars-{theme}.svg"
        path.write_text(make_svg(records, theme), encoding="utf-8")
        print(f"Wrote {path}")


if __name__ == "__main__":
    main()
