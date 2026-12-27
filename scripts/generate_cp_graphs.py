#!/usr/bin/env python3
"""Generate Codeforces and CodeChef rating + activity heatmap SVGs."""

from __future__ import annotations

import json
import os
import urllib.request
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

CF_HANDLE = os.environ.get("CF_HANDLE", "Vaishnavi12__")
CC_HANDLE = os.environ.get("CC_HANDLE", "vaishnavi_1223")
OUT_DIR = Path(__file__).resolve().parent.parent / "assets"

HEATMAP_COLORS = [
    "#ebedf0",  # 0
    "#c7d2fe",  # 1
    "#818cf8",  # 2
    "#6366f1",  # 3
    "#4338ca",  # 4+
]


def fetch_json(url: str, timeout: int = 20) -> dict:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (GitHub-Actions CP-Graph-Generator)"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def compute_max_streak(active_dates: set[date], start_date: date | None, end_date: date) -> int:
    if not active_dates:
        return 0
    filtered = sorted(
        d for d in active_dates if (start_date is None or d >= start_date) and d <= end_date
    )
    if not filtered:
        return 0
    best = 1
    cur = 1
    for i in range(1, len(filtered)):
        if (filtered[i] - filtered[i - 1]).days == 1:
            cur += 1
            best = max(best, cur)
        else:
            cur = 1
    return best


def color_for_count(count: int, max_count: int) -> str:
    if count <= 0:
        return HEATMAP_COLORS[0]
    if max_count <= 1:
        return HEATMAP_COLORS[4]
    ratio = count / max_count
    if ratio <= 0.25:
        return HEATMAP_COLORS[1]
    if ratio <= 0.50:
        return HEATMAP_COLORS[2]
    if ratio <= 0.75:
        return HEATMAP_COLORS[3]
    return HEATMAP_COLORS[4]


def render_svg(
    title: str,
    rating_points: list[tuple[datetime, int]],
    daily_counts: dict[date, int],
    metric_label: str,
    all_time_count: int,
    last_year_count: int,
    last_month_count: int,
    today: date,
) -> str:
    width = 860
    height = 610

    # Chart box
    cx0, cy0 = 96, 48
    cw, ch = 720, 220
    cx1, cy1 = cx0 + cw, cy0 + ch

    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{title}">',
        f'  <rect width="{width}" height="{height}" fill="#ffffff"/>',
        f'  <text x="{cx0 + cw / 2:.1f}" y="32" fill="#111827" font-family="DejaVu Sans, Arial, Helvetica, sans-serif" font-size="15" font-weight="600" text-anchor="middle">{title}</text>',
        f'  <text x="34" y="{cy0 + ch / 2:.1f}" fill="#111827" font-family="DejaVu Sans, Arial, Helvetica, sans-serif" font-size="13" text-anchor="middle" transform="rotate(-90 34 {cy0 + ch / 2:.1f})">Rating</text>',
    ]

    # Y-axis range
    if rating_points:
        ratings = [r for _, r in rating_points]
        r_min = min(ratings)
        r_max = max(ratings)
        pad = max(40, int((r_max - r_min) * 0.15) or 50)
        y_min = max(0, ((r_min - pad) // 100) * 100)
        y_max = ((r_max + pad + 99) // 100) * 100
        if y_max == y_min:
            y_max += 200
    else:
        y_min, y_max = 0, 1000

    # Horizontal grid & Y labels (5 ticks)
    num_y_ticks = 5
    for i in range(num_y_ticks + 1):
        val = y_min + (y_max - y_min) * i / num_y_ticks
        py = cy1 - (i / num_y_ticks) * ch
        parts.append(
            f'  <line x1="{cx0}" y1="{py:.1f}" x2="{cx1}" y2="{py:.1f}" stroke="#e5e7eb" stroke-width="1"/>'
        )
        parts.append(
            f'  <line x1="{cx0 - 4}" y1="{py:.1f}" x2="{cx0}" y2="{py:.1f}" stroke="#111827" stroke-width="1"/>'
        )
        parts.append(
            f'  <text x="{cx0 - 8}" y="{py + 4:.1f}" fill="#111827" font-family="DejaVu Sans, Arial, Helvetica, sans-serif" font-size="11.5" text-anchor="end">{int(round(val))}</text>'
        )

    # X-axis & Rating line
    if rating_points:
        times = [dt.timestamp() for dt, _ in rating_points]
        t_min, t_max = min(times), max(times)
        if t_max == t_min:
            t_min -= 86400
            t_max += 86400
        t_pad = (t_max - t_min) * 0.06
        tx_min, tx_max = t_min - t_pad, t_max + t_pad

        # 6 vertical grid lines & date ticks
        num_x_ticks = 6
        for i in range(num_x_ticks + 1):
            frac = i / num_x_ticks
            px = cx0 + frac * cw
            ts = tx_min + frac * (tx_max - tx_min)
            dt_label = datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%m-%d %H")
            parts.append(
                f'  <line x1="{px:.1f}" y1="{cy0}" x2="{px:.1f}" y2="{cy1}" stroke="#e5e7eb" stroke-width="1"/>'
            )
            parts.append(
                f'  <line x1="{px:.1f}" y1="{cy1}" x2="{px:.1f}" y2="{cy1 + 4}" stroke="#111827" stroke-width="1"/>'
            )
            parts.append(
                f'  <text x="{px:.1f}" y="{cy1 + 16}" fill="#111827" font-family="DejaVu Sans, Arial, Helvetica, sans-serif" font-size="11" text-anchor="end" transform="rotate(-28 {px:.1f} {cy1 + 16})">{dt_label}</text>'
            )

        pts: list[tuple[float, float]] = []
        for dt, r in rating_points:
            px = cx0 + ((dt.timestamp() - tx_min) / (tx_max - tx_min)) * cw
            py = cy1 - ((r - y_min) / (y_max - y_min)) * ch
            pts.append((px, py))

        polyline_str = " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
        parts.append(
            f'  <polyline points="{polyline_str}" fill="none" stroke="#1f77b4" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'
        )
        for px, py in pts:
            parts.append(
                f'  <circle cx="{px:.1f}" cy="{py:.1f}" r="3.5" fill="#1f77b4"/>'
            )
    else:
        parts.append(
            f'  <text x="{cx0 + cw / 2:.1f}" y="{cy0 + ch / 2:.1f}" fill="#6b7280" font-family="DejaVu Sans, Arial, Helvetica, sans-serif" font-size="13" text-anchor="middle">No rated contests yet</text>'
        )

    # Chart border box (drawn on top of gridlines)
    parts.append(
        f'  <rect x="{cx0}" y="{cy0}" width="{cw}" height="{ch}" fill="none" stroke="#111827" stroke-width="1.1"/>'
    )

    # 52-week Heatmap
    hm_x0 = 96
    hm_y0 = 352
    cell = 11
    gap = 2.6
    step = cell + gap

    # Start from Sunday 52 weeks ago
    days_since_sunday = (today.weekday() + 1) % 7
    end_sunday = today - timedelta(days=days_since_sunday)
    start_sunday = end_sunday - timedelta(weeks=52)

    max_daily = max((daily_counts.get(start_sunday + timedelta(days=d), 0) for d in range(53 * 7)), default=1)

    # Month labels
    last_month_drawn = -1
    for w in range(53):
        col_date = start_sunday + timedelta(days=w * 7)
        if col_date.month != last_month_drawn and col_date <= today:
            last_month_drawn = col_date.month
            mx = hm_x0 + w * step
            parts.append(
                f'  <text x="{mx:.1f}" y="{hm_y0 - 8}" fill="#6b7280" font-family="DejaVu Sans, Arial, Helvetica, sans-serif" font-size="11">{col_date.strftime("%b")}</text>'
            )

    # Day labels (Mon=1, Wed=3, Fri=5 in Sun=0..Sat=6)
    for row_idx, label in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        ly = hm_y0 + row_idx * step + 9
        parts.append(
            f'  <text x="{hm_x0 - 10}" y="{ly:.1f}" fill="#6b7280" font-family="DejaVu Sans, Arial, Helvetica, sans-serif" font-size="11" text-anchor="end">{label}</text>'
        )

    # Heatmap cells
    for w in range(53):
        for r in range(7):
            d = start_sunday + timedelta(days=w * 7 + r)
            if d > today:
                continue
            cnt = daily_counts.get(d, 0)
            fill = color_for_count(cnt, max_daily)
            rx = hm_x0 + w * step
            ry = hm_y0 + r * step
            parts.append(
                f'  <rect x="{rx:.1f}" y="{ry:.1f}" width="{cell}" height="{cell}" rx="2" fill="{fill}"/>'
            )

    # Summary Stats (2 rows x 3 cols)
    active_dates = {d for d, c in daily_counts.items() if c > 0}
    streak_all = compute_max_streak(active_dates, None, today)
    streak_year = compute_max_streak(active_dates, today - timedelta(days=365), today)
    streak_month = compute_max_streak(active_dates, today - timedelta(days=30), today)

    col_x = [96, 360, 624]
    row1_y = 486
    row2_y = 546

    top_stats = [
        (f"{all_time_count} {metric_label}", "for all time"),
        (f"{last_year_count} {metric_label}", "for the last year"),
        (f"{last_month_count} {metric_label}", "for the last month"),
    ]
    bot_stats = [
        (f"{streak_all} days", "in a row max."),
        (f"{streak_year} days", "in a row for the last year"),
        (f"{streak_month} days", "in a row for the last month"),
    ]

    for idx, (val_txt, sub_txt) in enumerate(top_stats):
        parts.append(
            f'  <text x="{col_x[idx]}" y="{row1_y}" fill="#111827" font-family="DejaVu Sans, Arial, Helvetica, sans-serif" font-size="20" font-weight="700">{val_txt}</text>'
        )
        parts.append(
            f'  <text x="{col_x[idx]}" y="{row1_y + 18}" fill="#6b7280" font-family="DejaVu Sans, Arial, Helvetica, sans-serif" font-size="11.5">{sub_txt}</text>'
        )

    for idx, (val_txt, sub_txt) in enumerate(bot_stats):
        parts.append(
            f'  <text x="{col_x[idx]}" y="{row2_y}" fill="#111827" font-family="DejaVu Sans, Arial, Helvetica, sans-serif" font-size="20" font-weight="700">{val_txt}</text>'
        )
        parts.append(
            f'  <text x="{col_x[idx]}" y="{row2_y + 18}" fill="#6b7280" font-family="DejaVu Sans, Arial, Helvetica, sans-serif" font-size="11.5">{sub_txt}</text>'
        )

    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def generate_codeforces(today: date) -> None:
    rating_res = fetch_json(f"https://codeforces.com/api/user.rating?handle={CF_HANDLE}")
    status_res = fetch_json(f"https://codeforces.com/api/user.status?handle={CF_HANDLE}")

    rating_points: list[tuple[datetime, int]] = []
    for item in rating_res.get("result", []):
        dt = datetime.fromtimestamp(item["ratingUpdateTimeSeconds"], tz=timezone.utc)
        rating_points.append((dt, int(item["newRating"])))

    curr = rating_points[-1][1] if rating_points else 0
    mx = max((r for _, r in rating_points), default=0)

    daily_counts: dict[date, int] = defaultdict(int)
    solved_all: set[tuple] = set()
    solved_year: set[tuple] = set()
    solved_month: set[tuple] = set()
    year_cutoff = today - timedelta(days=365)
    month_cutoff = today - timedelta(days=30)

    for sub in status_res.get("result", []):
        dt = datetime.fromtimestamp(sub["creationTimeSeconds"], tz=timezone.utc).date()
        daily_counts[dt] += 1
        if sub.get("verdict") == "OK":
            prob = sub.get("problem", {})
            key = (prob.get("contestId"), prob.get("index"), prob.get("name"))
            solved_all.add(key)
            if dt >= year_cutoff:
                solved_year.add(key)
            if dt >= month_cutoff:
                solved_month.add(key)

    svg = render_svg(
        title=f"Codeforces ({CF_HANDLE}) | Current: {curr} | Max: {mx}",
        rating_points=rating_points,
        daily_counts=daily_counts,
        metric_label="problems",
        all_time_count=len(solved_all),
        last_year_count=len(solved_year),
        last_month_count=len(solved_month),
        today=today,
    )
    (OUT_DIR / "codeforces.svg").write_text(svg, encoding="utf-8")


def generate_codechef(today: date) -> None:
    data = fetch_json(f"https://codechef-api.vercel.app/handle/{CC_HANDLE}")

    rating_points: list[tuple[datetime, int]] = []
    for item in data.get("ratingData", []):
        y = int(item["getyear"])
        m = int(item["getmonth"])
        d = int(item["getday"])
        dt = datetime(y, m, d, 12, 0, tzinfo=timezone.utc)
        rating_points.append((dt, int(item["rating"])))

    curr = int(data.get("currentRating") or (rating_points[-1][1] if rating_points else 0))
    mx = int(data.get("highestRating") or max((r for _, r in rating_points), default=0))

    daily_counts: dict[date, int] = defaultdict(int)
    year_cutoff = today - timedelta(days=365)
    month_cutoff = today - timedelta(days=30)
    all_cnt = 0
    year_cnt = 0
    month_cnt = 0

    for entry in data.get("heatMap", []):
        parts = [int(x) for x in entry["date"].split("-")]
        d = date(parts[0], parts[1], parts[2])
        val = int(entry["value"])
        daily_counts[d] += val
        all_cnt += val
        if d >= year_cutoff:
            year_cnt += val
        if d >= month_cutoff:
            month_cnt += val

    svg = render_svg(
        title=f"CodeChef ({CC_HANDLE}) | Current: {curr} | Max: {mx}",
        rating_points=rating_points,
        daily_counts=daily_counts,
        metric_label="submissions",
        all_time_count=all_cnt,
        last_year_count=year_cnt,
        last_month_count=month_cnt,
        today=today,
    )
    (OUT_DIR / "codechef.svg").write_text(svg, encoding="utf-8")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    today = datetime.now(timezone.utc).date()
    generate_codeforces(today)
    generate_codechef(today)
    print("Generated assets/codeforces.svg and assets/codechef.svg")


if __name__ == "__main__":
    main()
