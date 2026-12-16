"""Render the animated SVG cards for the profile dashboard.

All text is escaped before it reaches the SVG. The SVGs use only inline CSS
animations, system fonts, and no external references, so they render safely
through GitHub's image proxy and stay legible without JavaScript.
"""

from __future__ import annotations

import re
import textwrap
from datetime import datetime
from typing import Any
from xml.sax.saxutils import escape

from profile_data import parse_timestamp, relative_age

INK = "#071A1B"
TEXT = "#F4F7F1"
BODY = "#C9DDD5"
MUTED = "#94B1A9"
FAINT = "#6D8D86"
RULE_OPACITY = 0.13

ACCENTS = ["#7AD8C0", "#F5C56B", "#F58F78", "#A9B6FA", "#E5A7D4", "#BCD69A"]
STAT_COLORS = ACCENTS[:4]
LANG_OTHER = "#8CA8A0"
SERIF = "Georgia, 'Iowan Old Style', 'Palatino Linotype', 'Times New Roman', serif"
SANS = (
    "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', "
    "Helvetica, Arial, sans-serif"
)
LANG_COLORS = {
    "Go": "#67D7F0",
    "TypeScript": "#6FA8FF",
    "JavaScript": "#F0DB6A",
    "Python": "#7BB8F5",
    "Shell": "#B9E37A",
    "HTML": "#F28F78",
    "Svelte": "#FF7A66",
    "CSS": "#A9B6FA",
    "C": "#D0B4FF",
    "Dockerfile": "#7AD8C0",
    "Jupyter Notebook": "#F5A56B",
    "Other": LANG_OTHER,
}

_ILLEGAL_XML = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")

STYLE = """
    text { font-family: SYSTEM_SANS; }
    .serif { font-family: SYSTEM_SERIF; }
    .live { animation: pulse 1.2s ease-in-out 3; }
    .ping { transform-box: fill-box; transform-origin: center; animation: ping 2.4s ease-out 1 both; }
    .radar-sweep { animation: sweep 3.8s cubic-bezier(0.2, 0.75, 0.25, 1) both; transform-origin: RADAR_CENTER; }
    .blip { animation: pulse 1.6s ease-in-out 2; }
    .score-bar { transform-box: fill-box; transform-origin: left center; animation: grow 0.9s cubic-bezier(0.2, 0.7, 0.2, 1) both; }
    .spark-bar { transform-box: fill-box; transform-origin: center bottom; animation: rise 0.7s cubic-bezier(0.2, 0.7, 0.2, 1) both; }
    .week-bar { transform-box: fill-box; transform-origin: center bottom; animation: rise 0.75s cubic-bezier(0.2, 0.7, 0.22, 1) both; }
    .donut-seg { animation: fade 0.9s ease both; }
    @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.28; } }
    @keyframes ping { 0% { transform: scale(0.85); opacity: 0.55; } 75%, 100% { transform: scale(2.8); opacity: 0; } }
    @keyframes sweep { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
    @keyframes grow { from { transform: scaleX(0); } to { transform: scaleX(1); } }
    @keyframes rise { from { transform: scaleY(0); } to { transform: scaleY(1); } }
    @keyframes fade { from { opacity: 0; } to { opacity: 1; } }
    @media (prefers-reduced-motion: reduce) {
      .live, .ping, .radar-sweep, .blip, .score-bar, .spark-bar, .week-bar, .donut-seg {
        animation: none !important;
      }
    }
"""


def _esc(value: Any) -> str:
    return escape(_ILLEGAL_XML.sub("", str(value)), {'"': "&quot;", "'": "&apos;"})


def _fmt_int(value: Any) -> str:
    try:
        return f"{int(value):,}"
    except (TypeError, ValueError):
        return "0"


def _fmt_date(value: Any) -> str:
    parsed = parse_timestamp(value) if isinstance(value, str) else value
    if not isinstance(parsed, datetime):
        return ""
    return f"{parsed.day} {parsed.strftime('%b')} {parsed.year}, {parsed.strftime('%H:%M')} UTC"


def _fmt_week(value: str) -> str:
    parsed = parse_timestamp(value)
    if not parsed:
        return ""
    return f"{parsed.day:02d} {parsed.strftime('%b')}"


def _truncate(value: str, limit: int) -> str:
    if len(value) <= limit:
        return value
    return value[: limit - 1].rstrip() + "…"


def _wrap(value: str, width: int, max_lines: int) -> list[str]:
    lines = textwrap.wrap(
        value,
        width=width,
        break_long_words=True,
        break_on_hyphens=False,
    )
    if not lines:
        return []
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip() + "…"
    return lines


def _language_color(name: str) -> str:
    return LANG_COLORS.get(name, ACCENTS[3])


def _style(radar_center: str) -> str:
    return (
        STYLE.replace("SYSTEM_SANS", SANS)
        .replace("SYSTEM_SERIF", SERIF)
        .replace("RADAR_CENTER", radar_center)
    )


def _open_svg(width: int, height: int, title: str, desc: str, css: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="svg-title svg-desc">'
        f'<title id="svg-title">{_esc(title)}</title>'
        f'<desc id="svg-desc">{_esc(desc)}</desc>'
        f"<style><![CDATA[{css}]]></style>"
    )


def _radar_dial(cx: int, cy: int) -> str:
    r = 44
    return f"""
    <g>
      <circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#7AD8C0" stroke-opacity="0.22" stroke-width="1.3"/>
      <circle cx="{cx}" cy="{cy}" r="30" fill="none" stroke="#7AD8C0" stroke-opacity="0.32" stroke-width="1.1"/>
      <circle cx="{cx}" cy="{cy}" r="16" fill="none" stroke="#7AD8C0" stroke-opacity="0.42" stroke-width="1"/>
      <line x1="{cx - r}" y1="{cy}" x2="{cx + r}" y2="{cy}" stroke="#7AD8C0" stroke-opacity="0.14"/>
      <line x1="{cx}" y1="{cy - r}" x2="{cx}" y2="{cy + r}" stroke="#7AD8C0" stroke-opacity="0.14"/>
      <g class="radar-sweep">
        <path d="M{cx} {cy} L{cx} {cy - r} A{r} {r} 0 0 1 {cx + 31} {cy - 31} Z" fill="#7AD8C0" fill-opacity="0.16"/>
        <line x1="{cx}" y1="{cy}" x2="{cx}" y2="{cy - r}" stroke="#7AD8C0" stroke-width="1.8" stroke-linecap="round"/>
      </g>
      <circle cx="{cx + 12}" cy="{cy - 19}" r="3.2" fill="#F5C56B" class="blip"/>
      <circle cx="{cx - 19}" cy="{cy + 11}" r="2.8" fill="#F58F78" class="blip" style="animation-delay:1.1s"/>
      <circle cx="{cx + 8}" cy="{cy + 22}" r="2.4" fill="#A9B6FA" class="blip" style="animation-delay:2s"/>
      <circle cx="{cx}" cy="{cy}" r="3" fill="#F4F7F1"/>
    </g>"""


def render_radar_svg(data: dict[str, Any]) -> str:
    width = 1080
    row_h = 128
    header_h = 166
    footer_area = 82
    repos = data["top_repos"]
    height = header_h + len(repos) * row_h + footer_area
    updated = _fmt_date(data.get("updated_at"))
    weeks = int(data.get("weekly_window_weeks") or 12)
    names = ", ".join(f"{repo['name']} {repo['score']:.0f}" for repo in repos)
    desc = (
        f"Animated repository radar ranking {names}, by weighted public GitHub "
        f"activity, freshness, completeness, traction, and theme."
    )
    parts = [_open_svg(width, height, "Repository radar for momokii", desc, _style("1006px 88px"))]
    parts.append(
        f'<defs><linearGradient id="radar-shine" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0" stop-color="#7AD8C0" stop-opacity="0.10"/>'
        f'<stop offset="1" stop-color="#071A1B" stop-opacity="0"/></linearGradient></defs>'
    )
    parts.append(f'<rect width="{width}" height="{height}" fill="{INK}"/>')
    parts.append(f'<rect width="{width}" height="210" fill="url(#radar-shine)"/>')
    parts.append(
        f'<text x="56" y="80" class="serif" font-size="50" font-weight="700" fill="{TEXT}">Repository radar</text>'
    )
    subtitle = (
        f"Top {len(repos)} repositories by weighted signal. Bars show the last {weeks} weeks. "
        f"Updated {updated}"
    )
    parts.append(
        f'<circle cx="62" cy="111" r="4" fill="{ACCENTS[0]}" class="live"/>'
        f'<circle cx="62" cy="111" r="4" fill="{ACCENTS[0]}" class="ping"/>'
        f'<text x="76" y="117" font-size="17.5" fill="{MUTED}">{_esc(subtitle)}</text>'
    )
    parts.append(_radar_dial(1006, 88))
    parts.append(
        f'<text x="116" y="147" font-size="13.5" fill="{FAINT}">Repository</text>'
        f'<text x="1024" y="147" text-anchor="end" font-size="13.5" fill="{FAINT}">Weighted score and weekly commits</text>'
    )
    top = header_h
    for index, repo in enumerate(repos):
        accent = ACCENTS[index % len(ACCENTS)]
        parts.append(
            f'<line x1="56" y1="{top}" x2="1024" y2="{top}" stroke="{TEXT}" stroke-opacity="{RULE_OPACITY}"/>'
        )
        parts.append(
            f'<text x="56" y="{top + 48}" class="serif" font-size="38" fill="{accent}">{index + 1:02d}</text>'
        )
        parts.append(
            f'<text x="116" y="{top + 35}" font-size="26.5" font-weight="700" fill="{TEXT}">'
            f'{_esc(_truncate(repo["name"], 34))}</text>'
        )
        desc_text = repo.get("description") or "No description yet."
        desc_fill = BODY if repo.get("description") else FAINT
        for line_index, line in enumerate(_wrap(desc_text, 68, 2)):
            parts.append(
                f'<text x="116" y="{top + 61 + line_index * 22}" font-size="18.2" fill="{desc_fill}">'
                f"{_esc(line)}</text>"
            )
        pushed = parse_timestamp(repo.get("pushed_at"))
        age = relative_age(pushed, parse_timestamp(data["updated_at"])) if pushed else "recently"
        meta_parts = [
            repo.get("language") or "Other",
            f"{_fmt_int(repo.get('commits_90d'))} commits in 90d",
            f"pushed {age}",
        ]
        if int(repo.get("stars") or 0) > 0:
            stars = int(repo["stars"])
            meta_parts.append(f"{stars} star{'s' if stars != 1 else ''}")
        if int(repo.get("forks") or 0) > 0:
            forks = int(repo["forks"])
            meta_parts.append(f"{forks} fork{'s' if forks != 1 else ''}")
        meta = " / ".join(meta_parts)
        lang = repo.get("language") or "Other"
        parts.append(
            f'<circle cx="121" cy="{top + 101}" r="4" fill="{_language_color(lang)}"/>'
            f'<text x="133" y="{top + 106}" font-size="15.2" fill="{FAINT}">{_esc(meta)}</text>'
        )
        score = max(0.0, min(100.0, float(repo.get("score") or 0)))
        parts.append(
            f'<text x="1024" y="{top + 43}" text-anchor="end" class="serif" font-size="38" fill="{accent}">'
            f'{score:.0f}</text>'
        )
        parts.append(
            f'<rect x="850" y="{top + 52}" width="174" height="8" rx="4" fill="#FFFFFF" fill-opacity="0.10"/>'
            f'<rect x="850" y="{top + 52}" width="{max(6, 174 * score / 100):.1f}" height="8" rx="4" '
            f'fill="{accent}" class="score-bar" style="animation-delay:{index * 70}ms"/>'
        )
        weekly = repo.get("weekly") or []
        if weekly:
            max_week = max(1, max(int(value) for value in weekly))
            for week_index, value in enumerate(weekly):
                bar_h = max(2.0, (int(value) / max_week) * 27.0) if value else 2.0
                bar_x = 850 + week_index * 15
                bar_y = top + 108 - bar_h
                opacity = "0.95" if week_index == len(weekly) - 1 else "0.55"
                parts.append(
                    f'<rect x="{bar_x}" y="{bar_y:.1f}" width="8" height="{bar_h:.1f}" rx="2" '
                    f'fill="{accent}" fill-opacity="{opacity}" class="spark-bar" '
                    f'style="animation-delay:{index * 70 + week_index * 18}ms"/>'
                )
        top += row_h
    weights = data.get("weights") or {}
    order = [
        ("activity", "activity"),
        ("freshness", "freshness"),
        ("completeness", "completeness"),
        ("traction", "traction"),
        ("theme", "theme"),
    ]
    formula = "Score = " + " + ".join(
        f"{int(round(float(weights.get(key, 0)) * 100))}% {label}" for key, label in order
    )
    formula += " + curated boost."
    parts.append(
        f'<text x="56" y="{height - 32}" font-size="14.5" fill="{FAINT}">{_esc(formula)}</text>'
    )
    parts.append("</svg>")
    return "".join(parts)


def render_signal_svg(data: dict[str, Any]) -> str:
    width = 1080
    height = 548
    updated = _fmt_date(data.get("updated_at"))
    latest = data.get("latest_push") or {}
    latest_text = (
        f"Latest push: {latest.get('name')} ({latest.get('age')})" if latest else "Latest push: —"
    )
    desc = (
        f"Animated snapshot of {_fmt_int(data.get('repo_count'))} public repositories, "
        f"{_fmt_int(data.get('total_stars'))} stars, {_fmt_int(data.get('total_commits_90d'))} "
        "commits in 90 days, weekly commit rhythm, and primary-language mix."
    )
    parts = [_open_svg(width, height, "Shipping signal for momokii", desc, _style("0px 0px"))]
    parts.append(
        f'<defs>'
        f'<linearGradient id="bar-fill" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="#7AD8C0"/><stop offset="1" stop-color="#2E7F71"/>'
        f'</linearGradient>'
        f'<linearGradient id="bar-now" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="#F5C56B"/><stop offset="1" stop-color="#E8876D"/>'
        f'</linearGradient>'
        f'</defs>'
    )
    parts.append(f'<rect width="{width}" height="{height}" fill="{INK}"/>')
    parts.append(
        f'<text x="56" y="68" class="serif" font-size="44" font-weight="700" fill="{TEXT}">Shipping signal</text>'
        f'<text x="1024" y="67" text-anchor="end" font-size="15.5" fill="{MUTED}">{_esc(latest_text)}</text>'
    )
    parts.append(
        f'<text x="56" y="103" font-size="17.5" fill="{MUTED}">'
        f"Weekly commits across the radar repositories and primary-language mix across public repositories."
        f"</text>"
    )
    stats = [
        (_fmt_int(data.get("repo_count")), "public repositories", STAT_COLORS[0]),
        (_fmt_int(data.get("total_stars")), "stars earned", STAT_COLORS[1]),
        (_fmt_int(data.get("total_commits_90d")), "commits in 90 days", STAT_COLORS[2]),
        (data.get("top_language") or "Other", "top language", STAT_COLORS[3]),
    ]
    positions = [56, 300, 548, 794]
    for index, ((value, label, color), x) in enumerate(zip(stats, positions)):
        if index:
            parts.append(
                f'<line x1="{x - 24}" y1="142" x2="{x - 24}" y2="202" stroke="{TEXT}" stroke-opacity="{RULE_OPACITY}"/>'
            )
        parts.append(
            f'<text x="{x}" y="177" class="serif" font-size="38" fill="{color}">{_esc(_truncate(str(value), 12))}</text>'
            f'<text x="{x}" y="200" font-size="14.5" fill="{MUTED}">{_esc(label)}</text>'
        )
    parts.append(
        f'<text x="56" y="247" font-size="20.5" font-weight="700" fill="{TEXT}">Weekly rhythm</text>'
    )
    totals = [int(value) for value in (data.get("weekly_totals") or [])]
    max_total = max(totals) if totals else 1
    max_total = max(1, max_total)
    parts.append(
        f'<text x="622" y="246" text-anchor="end" font-size="13.5" fill="{FAINT}">peak {_fmt_int(max_total)}</text>'
    )
    parts.append(
        f'<text x="664" y="247" font-size="20.5" font-weight="700" fill="{TEXT}">Language mix</text>'
    )
    parts.append(
        f'<line x1="646" y1="238" x2="646" y2="480" stroke="{TEXT}" stroke-opacity="0.08"/>'
    )
    chart_top = 270
    baseline = 438
    chart_height = baseline - chart_top
    plot_left = 86
    plot_right = 620
    if totals:
        step = (plot_right - plot_left) / len(totals)
        bar_w = min(26.0, step * 0.58)
        for fraction in (0.25, 0.5, 0.75, 1.0):
            y = baseline - chart_height * fraction
            parts.append(
                f'<line x1="{plot_left}" y1="{y:.1f}" x2="{plot_right}" y2="{y:.1f}" '
                f'stroke="{TEXT}" stroke-opacity="0.055"/>'
            )
        parts.append(
            f'<line x1="{plot_left}" y1="{baseline}" x2="{plot_right}" y2="{baseline}" '
            f'stroke="{TEXT}" stroke-opacity="0.18"/>'
        )
        week_starts = data.get("week_starts") or []
        for idx, value in enumerate(totals):
            x = plot_left + idx * step + (step - bar_w) / 2
            bar_h = max(3.0, value / max_total * chart_height) if value else 2.0
            y = baseline - bar_h
            is_last = idx == len(totals) - 1
            fill = "url(#bar-now)" if is_last else "url(#bar-fill)"
            parts.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" rx="5" '
                f'fill="{fill}" class="week-bar" style="animation-delay:{idx * 35}ms"/>'
            )
            if idx in {0, len(totals) // 3, (2 * len(totals)) // 3, len(totals) - 1} and idx < len(week_starts):
                label = _fmt_week(week_starts[idx])
                if label:
                    parts.append(
                        f'<text x="{x + bar_w / 2:.1f}" y="463" text-anchor="middle" font-size="12.5" '
                        f'fill="{FAINT}">{_esc(label)}</text>'
                    )
    languages = data.get("languages") or []
    donut_cx, donut_cy, radius, stroke = 744, 360, 76, 23
    circumference = 2 * 3.141592653589793 * radius
    offset = 0.0
    parts.append(
        f'<circle cx="{donut_cx}" cy="{donut_cy}" r="{radius}" fill="none" stroke="#FFFFFF" '
        f'stroke-opacity="0.07" stroke-width="{stroke}"/>'
    )
    for index, item in enumerate(languages):
        share = max(0.0, float(item.get("share") or 0))
        seg = share * circumference
        length = max(2.0, seg - 2.0)
        if item.get("name") == "Other":
            color = LANG_OTHER
        else:
            color = ACCENTS[index % len(ACCENTS)]
        parts.append(
            f'<circle cx="{donut_cx}" cy="{donut_cy}" r="{radius}" fill="none" stroke="{color}" '
            f'stroke-width="{stroke}" stroke-dasharray="{length:.2f} {circumference - length:.2f}" '
            f'stroke-dashoffset="{-offset:.2f}" transform="rotate(-90 {donut_cx} {donut_cy})" '
            f'class="donut-seg" style="animation-delay:{index * 60}ms"/>'
        )
        offset += seg
    parts.append(
        f'<text x="{donut_cx}" y="{donut_cy + 4}" text-anchor="middle" class="serif" font-size="34" fill="{TEXT}">'
        f'{_esc(_fmt_int(data.get("repo_count")))}</text>'
        f'<text x="{donut_cx}" y="{donut_cy + 28}" text-anchor="middle" font-size="13" fill="{MUTED}">repos</text>'
    )
    if languages:
        line_h = 23
        total_h = len(languages) * line_h
        legend_y = donut_cy - total_h / 2 + 15
        for index, item in enumerate(languages):
            y = legend_y + index * line_h
            color = LANG_OTHER if item.get("name") == "Other" else ACCENTS[index % len(ACCENTS)]
            share = round(float(item.get("share") or 0) * 100)
            parts.append(
                f'<circle cx="864" cy="{y - 4:.1f}" r="5" fill="{color}"/>'
                f'<text x="878" y="{y:.1f}" font-size="15.2" fill="{TEXT}">{_esc(_truncate(str(item.get("name")), 14))}</text>'
                f'<text x="1024" y="{y:.1f}" text-anchor="end" font-size="13.8" fill="{MUTED}">'
                f'{_esc(_fmt_int(item.get("count")))} ({share}%)</text>'
            )
    parts.append(
        f'<line x1="56" y1="498" x2="1024" y2="498" stroke="{TEXT}" stroke-opacity="{RULE_OPACITY}"/>'
        f'<text x="56" y="526" font-size="14.5" fill="{FAINT}">Public GitHub data only. Refreshed automatically by GitHub Actions.</text>'
        f'<text x="1024" y="526" text-anchor="end" font-size="14.5" fill="{FAINT}">Updated {_esc(updated)}</text>'
    )
    parts.append("</svg>")
    return "".join(parts)
