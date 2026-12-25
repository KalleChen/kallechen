"""Render the public GitHub contribution calendar from stdin."""

import re
import sys
from datetime import date, timedelta
from pathlib import Path


def calendar(page):
    # GitHub puts dates on the cells and counts on their matching tooltips.
    cells = dict(re.findall(r'data-date="([\d-]+)" id="(contribution-day-component-[^"]+)"', page))
    counts = dict(re.findall(
        r'for="(contribution-day-component-[^"]+)"[^>]*>(No|[\d,]+) contributions? on', page
    ))
    if not cells or not counts:
        raise ValueError("Could not read GitHub's public contribution calendar")
    end = date.fromisoformat(max(cells))
    start = end - timedelta(weeks=25, days=end.isoweekday() % 7)
    days = {}
    for offset in range((end - start).days + 1):
        day = start + timedelta(days=offset)
        count = counts[cells[day.isoformat()]]
        days[day] = 0 if count == "No" else int(count.replace(",", ""))
    return days


def render(days):
    start, end = min(days), max(days)
    total = sum(days.values())
    active = sum(n > 0 for n in days.values())
    peak = max(days.values())
    period = f"{start:%b %d} – {end:%b %d, %Y}"
    colors = ["#302d49", "#7256cc", "#aa71ff", "#fb4797", "#ffcc64"]
    svg = [f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="320" viewBox="0 0 900 320">
<title>{period} · {total} contributions over {active} active days · peak of {peak} in one day</title>
<style>text{{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;fill:#cbc8dd;font-size:19px}}
.number{{font-weight:700;fill:#a9fef7;font-size:30px}}</style>
<defs><radialGradient id="glow" cx="74%" cy="53%" r="55%">
<stop stop-color="#302147"/><stop offset="1" stop-color="#141321"/>
</radialGradient></defs>
<rect width="900" height="320" rx="8" fill="url(#glow)"/>
<g transform="translate(36 0)">
<text y="49" style="fill:#fe428e;font-size:28px;font-weight:700">GitHub activity</text>
<text y="80">{period}</text>
<text y="157" class="number" style="font-size:68px;fill:#faf8ff">{total:,}</text>
<text y="185" style="font-size:22px">contributions</text>
<path d="M0 211H220" stroke="#39344f"/>
<text y="253" class="number">{active}</text><text y="279">Active days</text>
<text x="135" y="253" class="number">{peak}</text><text x="135" y="279">Daily high</text>
</g>"""]
    # Paint back to front. Square-root scaling keeps small days visible beside spikes.
    for week in reversed(range(26)):
        for weekday in range(7):
            day = start + timedelta(weeks=week, days=weekday)
            if day > end:
                break
            count = days[day]
            x, y = 306 + 17 * (week + weekday), 210 - 5 * week + 10 * weekday
            height = 3 + round(72 * (count / peak) ** 0.5) if count else 3
            color = colors[sum(count >= n for n in (1, 3, 6, 12))]
            svg.append(f'<g transform="translate({x} {y - height})" fill="{color}">'
                       f'<path d="M-16 -2 0 7 16 2v{height}l-16 5 -16 -9Z"/>'
                       f'<path fill="#0a0923" opacity=".42" d="M-16 -2 0 7v{height}l-16 -9Z"/>'
                       f'<path fill="#0a0923" opacity=".2" d="M0 7 16 2v{height}l-16 5Z"/>'
                       '<path d="M-16 -2 0 -7 16 2 0 7Z"/></g>')
            if day.day == 1:
                svg.append(f'<text x="{402 + 17 * week}" y="{298 - 5 * week}">{day:%b}</text>')
    return "\n".join(svg + ["</svg>", ""])


if __name__ == "__main__":
    Path("images/activity.svg").write_text(render(calendar(sys.stdin.read())), encoding="utf-8")
