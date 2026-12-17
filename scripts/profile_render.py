"""Render the animated, theme-aware profile dashboard.

Output is one combined SVG per GitHub theme (light/dark) so the radar and
signal panels sit on the same sheet, without gaps or clashing dark cards on a
light profile. The SVG uses only inline CSS animations, system fonts, and no
external references; scripts and external resources are blocked when an SVG is
loaded through an <img>/<picture> element.
"""

from __future__ import annotations

import re
import textwrap
from datetime import datetime
from typing import Any
from xml.sax.saxutils import escape

from profile_data import parse_timestamp, relative_age

SERIF = "Georgia, 'Iowan Old Style', 'Palatino Linotype', 'Times New Roman', serif"
SANS = (
    "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', "
    "Helvetica, Arial, sans-serif"
)

_ILLEGAL_XML = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")

PALETTES: dict[str, dict[str, Any]] = {
    "dark": {
        "bg": "#091B1C",
        "text": "#F4F7F1",
        "body": "#C9DDD5",
        "muted": "#94B1A9",
        "faint": "#6D8D86",
        "rule": "#F4F7F1",
        "rule_opacity": 0.13,
        "track": "#FFFFFF",
        "track_opacity": 0.10,
        "accents": ["#7AD8C0", "#F5C56B", "#F58F78", "#A9B6FA", "#E5A7D4", "#BCD69A"],
        "other": "#8CA8A0",
        "shine": "#7AD8C0",
        "shine_opacity": 0.10,
        "radar": "#7AD8C0",
        "bar_start": "#7AD8C0",
        "bar_end": "#2E7F71",
        "bar_now_start": "#F5C56B",
        "bar_now_end": "#E8876D",
        "lang_colors": {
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
            "Other": "#8CA8A0",
        },
    },
    "light": {
        "bg": "#EDF2EE",
        "text": "#0B1E22",
        "body": "#385459",
        "muted": "#486266",
        "faint": "#566F71",
        "rule": "#0B1E22",
        "rule_opacity": 0.14,
        "track": "#0B1E22",
        "track_opacity": 0.12,
        "accents": ["#0B6F62", "#8A5A00", "#B5432C", "#3F55B5", "#8A3B78", "#4F6A1E"],
        "other": "#566F71",
        "shine": "#0C7C6B",
        "shine_opacity": 0.0,
        "radar": "#0B6F62",
        "bar_start": "#0C7C6B",
        "bar_end": "#7CC4B2",
        "bar_now_start": "#A46B00",
        "bar_now_end": "#D6A040",
        "lang_colors": {
            "Go": "#0A7E99",
            "TypeScript": "#3558B0",
            "JavaScript": "#8A5A00",
            "Python": "#3467A8",
            "Shell": "#4E7419",
            "HTML": "#B5432C",
            "Svelte": "#B5432C",
            "CSS": "#3F55B5",
            "C": "#6B4A9C",
            "Dockerfile": "#0B6F62",
            "Jupyter Notebook": "#A55A00",
            "Other": "#566F71",
        },
    },
}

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
    .pulse-bar { transform-box: fill-box; transform-origin: center bottom; animation: rise 0.7s cubic-bezier(0.2, 0.7, 0.2, 1) both; }
    .donut-seg { animation: fade 0.9s ease both; }
    @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.28; } }
    @keyframes ping { 0% { transform: scale(0.85); opacity: 0.55; } 75%, 100% { transform: scale(2.8); opacity: 0; } }
    @keyframes sweep { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
    @keyframes grow { from { transform: scaleX(0); } to { transform: scaleX(1); } }
    @keyframes rise { from { transform: scaleY(0); } to { transform: scaleY(1); } }
    @keyframes fade { from { opacity: 0; } to { opacity: 1; } }
    @media (prefers-reduced-motion: reduce) {
      .live, .ping, .radar-sweep, .blip, .score-bar, .spark-bar, .week-bar, .pulse-bar, .donut-seg {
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


def _language_color(name: str, palette: dict[str, Any]) -> str:
    return palette["lang_colors"].get(name, palette["accents"][3])


def _style(radar_center: str) -> str:
    return (
        STYLE.replace("SYSTEM_SANS", SANS)
        .replace("SYSTEM_SERIF", SERIF)
        .replace("RADAR_CENTER", radar_center)
    )


def _open_svg(
    width: int,
    height: int,
    title: str,
    desc: str,
    css: str,
    theme: str,
) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="svg-title svg-desc" '
        f'data-theme="{_esc(theme)}">'
        f'<title id="svg-title">{_esc(title)}</title>'
        f'<desc id="svg-desc">{_esc(desc)}</desc>'
        f"<style><![CDATA[{css}]]></style>"
    )


def _radar_dial(cx: int, cy: int, palette: dict[str, Any]) -> str:
    r = 44
    accent = palette["radar"]
    accents = palette["accents"]
    return f"""
    <g>
      <circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{accent}" stroke-opacity="0.22" stroke-width="1.3"/>
      <circle cx="{cx}" cy="{cy}" r="30" fill="none" stroke="{accent}" stroke-opacity="0.32" stroke-width="1.1"/>
      <circle cx="{cx}" cy="{cy}" r="16" fill="none" stroke="{accent}" stroke-opacity="0.42" stroke-width="1"/>
      <line x1="{cx - r}" y1="{cy}" x2="{cx + r}" y2="{cy}" stroke="{accent}" stroke-opacity="0.14"/>
      <line x1="{cx}" y1="{cy - r}" x2="{cx}" y2="{cy + r}" stroke="{accent}" stroke-opacity="0.14"/>
      <g class="radar-sweep">
        <path d="M{cx} {cy} L{cx} {cy - r} A{r} {r} 0 0 1 {cx + 31} {cy - 31} Z" fill="{accent}" fill-opacity="0.16"/>
        <line x1="{cx}" y1="{cy}" x2="{cx}" y2="{cy - r}" stroke="{accent}" stroke-width="1.8" stroke-linecap="round"/>
      </g>
      <circle cx="{cx + 12}" cy="{cy - 19}" r="3.2" fill="{accents[1]}" class="blip"/>
      <circle cx="{cx - 19}" cy="{cy + 11}" r="2.8" fill="{accents[2]}" class="blip" style="animation-delay:1.1s"/>
      <circle cx="{cx + 8}" cy="{cy + 22}" r="2.4" fill="{accents[3]}" class="blip" style="animation-delay:2s"/>
      <circle cx="{cx}" cy="{cy}" r="3" fill="{palette['text']}"/>
    </g>"""


def _radar_section(data: dict[str, Any], palette: dict[str, Any], y0: int) -> tuple[list[str], int]:
    """Build the radar block starting at y0. Returns (parts, height_from_y0)."""
    row_h = 128
    header_h = 166
    repos = data["top_repos"]
    rows_end = y0 + header_h + len(repos) * row_h
    height = header_h + len(repos) * row_h + 64
    text = palette["text"]
    body = palette["body"]
    muted = palette["muted"]
    faint = palette["faint"]
    accents = palette["accents"]
    parts: list[str] = []
    parts.append(
        f'<text x="56" y="{y0 + 80}" class="serif" font-size="50" font-weight="700" fill="{text}">Repository radar</text>'
    )
    weeks = int(data.get("weekly_window_weeks") or 12)
    subtitle = (
        f"Top {len(repos)} repositories by weighted signal. "
        f"Bars show the last {weeks} weeks."
    )
    parts.append(
        f'<circle cx="62" cy="{y0 + 111}" r="4" fill="{accents[0]}" class="live"/>'
        f'<circle cx="62" cy="{y0 + 111}" r="4" fill="{accents[0]}" class="ping"/>'
        f'<text x="76" y="{y0 + 117}" font-size="17.5" fill="{muted}">{_esc(subtitle)}</text>'
    )
    parts.append(_radar_dial(1006, y0 + 88, palette))
    parts.append(
        f'<text x="116" y="{y0 + 147}" font-size="13.5" fill="{faint}">Repository</text>'
        f'<text x="1024" y="{y0 + 147}" text-anchor="end" font-size="13.5" fill="{faint}">Weighted score and weekly commits</text>'
    )
    top = y0 + header_h
    for index, repo in enumerate(repos):
        accent = accents[index % len(accents)]
        parts.append(
            f'<line x1="56" y1="{top}" x2="1024" y2="{top}" stroke="{palette["rule"]}" stroke-opacity="{palette["rule_opacity"]}"/>'
        )
        parts.append(
            f'<text x="56" y="{top + 48}" class="serif" font-size="38" fill="{accent}">{index + 1:02d}</text>'
        )
        parts.append(
            f'<text x="116" y="{top + 35}" font-size="26.5" font-weight="700" fill="{text}">'
            f'{_esc(_truncate(repo["name"], 34))}</text>'
        )
        desc_text = repo.get("description") or "No description yet."
        desc_fill = body if repo.get("description") else faint
        for line_index, line in enumerate(_wrap(desc_text, 68, 2)):
            parts.append(
                f'<text x="116" y="{top + 61 + line_index * 22}" font-size="18.2" fill="{desc_fill}">'
                f"{_esc(line)}</text>"
            )
        pushed = parse_timestamp(repo.get("pushed_at"))
        updated = parse_timestamp(data.get("updated_at"))
        age = relative_age(pushed, updated) if pushed and updated else "recently"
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
            f'<circle cx="121" cy="{top + 101}" r="4" fill="{_language_color(lang, palette)}"/>'
            f'<text x="133" y="{top + 106}" font-size="15.2" fill="{faint}">{_esc(meta)}</text>'
        )
        score = max(0.0, min(100.0, float(repo.get("score") or 0)))
        parts.append(
            f'<text x="1024" y="{top + 43}" text-anchor="end" class="serif" font-size="38" fill="{accent}">'
            f'{score:.0f}</text>'
        )
        parts.append(
            f'<rect x="850" y="{top + 52}" width="174" height="8" rx="4" fill="{palette["track"]}" fill-opacity="{palette["track_opacity"]}"/>'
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
        f'<text x="56" y="{rows_end + 38}" font-size="14.5" fill="{faint}">{_esc(formula)}</text>'
    )
    return parts, height


def _signal_section(data: dict[str, Any], palette: dict[str, Any], y0: int) -> tuple[list[str], int]:
    """Build the signal block starting at y0. Returns (parts, height_from_y0)."""
    height = 548
    updated = _fmt_date(data.get("updated_at"))
    latest = data.get("latest_push") or {}
    latest_text = (
        f"Latest push: {latest.get('name')} ({latest.get('age')})" if latest else "Latest push: —"
    )
    text = palette["text"]
    body = palette["body"]
    muted = palette["muted"]
    faint = palette["faint"]
    accents = palette["accents"]
    parts: list[str] = []
    parts.append(
        f'<text x="56" y="{y0 + 68}" class="serif" font-size="44" font-weight="700" fill="{text}">Shipping signal</text>'
        f'<text x="1024" y="{y0 + 67}" text-anchor="end" font-size="15.5" fill="{muted}">{_esc(latest_text)}</text>'
    )
    parts.append(
        f'<text x="56" y="{y0 + 103}" font-size="17.5" fill="{muted}">'
        f"Weekly commits across the radar repositories and primary-language mix across public repositories."
        f"</text>"
    )
    stats = [
        (_fmt_int(data.get("repo_count")), "public repositories", accents[0]),
        (_fmt_int(data.get("total_stars")), "stars earned", accents[1]),
        (_fmt_int(data.get("total_forks")), "forks", accents[2]),
        (_fmt_int(data.get("total_commits_90d")), "commits in 90 days", accents[3]),
        (data.get("top_language") or "Other", "top language", accents[4]),
    ]
    positions = [56, 248, 450, 652, 854]
    for index, ((value, label, color), x) in enumerate(zip(stats, positions)):
        if index:
            parts.append(
                f'<line x1="{x - 24}" y1="{y0 + 142}" x2="{x - 24}" y2="{y0 + 202}" stroke="{palette["rule"]}" stroke-opacity="{palette["rule_opacity"]}"/>'
            )
        parts.append(
            f'<text x="{x}" y="{y0 + 177}" class="serif" font-size="38" fill="{color}">{_esc(_truncate(str(value), 12))}</text>'
            f'<text x="{x}" y="{y0 + 200}" font-size="14.5" fill="{muted}">{_esc(label)}</text>'
        )
    parts.append(
        f'<text x="56" y="{y0 + 247}" font-size="20.5" font-weight="700" fill="{text}">Weekly rhythm</text>'
    )
    totals = [int(value) for value in (data.get("weekly_totals") or [])]
    max_total = max(totals) if totals else 1
    max_total = max(1, max_total)
    parts.append(
        f'<text x="622" y="{y0 + 246}" text-anchor="end" font-size="13.5" fill="{faint}">peak {_fmt_int(max_total)}</text>'
    )
    parts.append(
        f'<text x="664" y="{y0 + 247}" font-size="20.5" font-weight="700" fill="{text}">Language mix</text>'
    )
    parts.append(
        f'<line x1="646" y1="{y0 + 238}" x2="646" y2="{y0 + 480}" stroke="{palette["rule"]}" stroke-opacity="0.08"/>'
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
            y = y0 + baseline - chart_height * fraction
            parts.append(
                f'<line x1="{plot_left}" y1="{y:.1f}" x2="{plot_right}" y2="{y:.1f}" '
                f'stroke="{palette["rule"]}" stroke-opacity="0.055"/>'
            )
        parts.append(
            f'<line x1="{plot_left}" y1="{y0 + baseline}" x2="{plot_right}" y2="{y0 + baseline}" '
            f'stroke="{palette["rule"]}" stroke-opacity="0.18"/>'
        )
        week_starts = data.get("week_starts") or []
        for idx, value in enumerate(totals):
            x = plot_left + idx * step + (step - bar_w) / 2
            bar_h = max(3.0, value / max_total * chart_height) if value else 2.0
            y = y0 + baseline - bar_h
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
                        f'<text x="{x + bar_w / 2:.1f}" y="{y0 + 463}" text-anchor="middle" font-size="12.5" '
                        f'fill="{faint}">{_esc(label)}</text>'
                    )
    languages = data.get("languages") or []
    donut_x, donut_y, radius, stroke = 744, y0 + 360, 76, 23
    circumference = 2 * 3.141592653589793 * radius
    offset = 0.0
    parts.append(
        f'<circle cx="{donut_x}" cy="{donut_y}" r="{radius}" fill="none" stroke="{palette["rule"]}" '
        f'stroke-opacity="0.07" stroke-width="{stroke}"/>'
    )
    for index, item in enumerate(languages):
        share = max(0.0, float(item.get("share") or 0))
        seg = share * circumference
        length = max(2.0, seg - 2.0)
        color = palette["other"] if item.get("name") == "Other" else accents[index % len(accents)]
        parts.append(
            f'<circle cx="{donut_x}" cy="{donut_y}" r="{radius}" fill="none" stroke="{color}" '
            f'stroke-width="{stroke}" stroke-dasharray="{length:.2f} {circumference - length:.2f}" '
            f'stroke-dashoffset="{-offset:.2f}" transform="rotate(-90 {donut_x} {donut_y})" '
            f'class="donut-seg" style="animation-delay:{index * 60}ms"/>'
        )
        offset += seg
    parts.append(
        f'<text x="{donut_x}" y="{donut_y + 4}" text-anchor="middle" class="serif" font-size="34" fill="{text}">'
        f'{_esc(_fmt_int(data.get("repo_count")))}</text>'
        f'<text x="{donut_x}" y="{donut_y + 28}" text-anchor="middle" font-size="13" fill="{muted}">repos</text>'
    )
    if languages:
        line_h = 23
        total_h = len(languages) * line_h
        legend_y = donut_y - total_h / 2 + 15
        for index, item in enumerate(languages):
            y = legend_y + index * line_h
            color = palette["other"] if item.get("name") == "Other" else accents[index % len(accents)]
            share = round(float(item.get("share") or 0) * 100)
            parts.append(
                f'<circle cx="864" cy="{y - 4:.1f}" r="5" fill="{color}"/>'
                f'<text x="878" y="{y:.1f}" font-size="15.2" fill="{text}">{_esc(_truncate(str(item.get("name")), 14))}</text>'
                f'<text x="1024" y="{y:.1f}" text-anchor="end" font-size="13.8" fill="{muted}">'
                f'{_esc(_fmt_int(item.get("count")))} ({share}%)</text>'
            )
    parts.append(
        f'<line x1="56" y1="{y0 + 498}" x2="1024" y2="{y0 + 498}" stroke="{palette["rule"]}" stroke-opacity="{palette["rule_opacity"]}"/>'
        f'<text x="56" y="{y0 + 526}" font-size="14.5" fill="{faint}">Public GitHub data only. Refreshed automatically by GitHub Actions.</text>'
        f'<text x="1024" y="{y0 + 526}" text-anchor="end" font-size="14.5" fill="{faint}">Updated {_esc(updated)}</text>'
    )
    return parts, height


def _pulse_section(data: dict[str, Any], palette: dict[str, Any], y0: int) -> tuple[list[str], int]:
    """Build recent ships and the aggregated 52-week activity strip."""
    ships = data.get("latest_ships") or []
    height = max(424, 162 + len(ships) * 46 + 24)
    text = palette["text"]
    muted = palette["muted"]
    faint = palette["faint"]
    accents = palette["accents"]
    weeks = [int(value) for value in (data.get("participation_weeks") or [])]
    parts: list[str] = []
    total_label = (
        f"52-week total: {_fmt_int(data.get('participation_total', sum(weeks)))} commits"
        if weeks
        else "52-week activity unavailable"
    )
    parts.append(
        f'<text x="56" y="{y0 + 68}" class="serif" font-size="44" font-weight="700" fill="{text}">Pulse</text>'
        f'<text x="1024" y="{y0 + 67}" text-anchor="end" font-size="15.5" fill="{muted}">{_esc(total_label)}</text>'
        f'<text x="56" y="{y0 + 103}" font-size="17.5" fill="{muted}">'
        f'Newest pushes, releases, and weekly public default-branch commit activity over 52 weeks.</text>'
        f'<text x="56" y="{y0 + 142}" font-size="13.5" fill="{faint}">Recent ships</text>'
        f'<text x="600" y="{y0 + 142}" font-size="13.5" fill="{faint}">52-week commit activity</text>'
    )
    displayed = ships
    for index, ship in enumerate(displayed):
        top = y0 + 162 + index * 46
        accent = accents[index % len(accents)]
        parts.append(
            f'<circle cx="64" cy="{top + 10}" r="4" fill="{accent}"/>'
            f'<text x="78" y="{top + 15}" font-size="18.5" font-weight="700" fill="{text}">'
            f'{_esc(_truncate(ship.get("name") or "Unknown", 28))}</text>'
        )
        age = ship.get("age") or "recently"
        parts.append(
            f'<text x="560" y="{top + 15}" text-anchor="end" font-size="13.2" fill="{faint}">{_esc(age)}</text>'
        )
        release = ship.get("latest_release") or {}
        raw_tag = _truncate(str(release.get("tag") or ""), 14)
        tag = f"release {raw_tag}" if raw_tag else ""
        if tag and release.get("age"):
            tag = f"{tag} ({release['age']})"
        description = ship.get("description") or "No description yet."
        description_limit = (
            max(20, min(64, int((466 - len(tag) * 6.4) / 6.6))) if tag else 64
        )
        description = _truncate(description, description_limit)
        parts.append(
            f'<text x="78" y="{top + 34}" font-size="13.6" fill="{faint}">{_esc(description)}</text>'
        )
        if tag:
            parts.append(
                f'<text x="560" y="{top + 34}" text-anchor="end" font-size="12.8" font-weight="600" fill="{accent}">{_esc(tag)}</text>'
            )
        if index < len(displayed) - 1:
            parts.append(
                f'<line x1="56" y1="{top + 44}" x2="560" y2="{top + 44}" stroke="{palette["rule"]}" stroke-opacity="0.07"/>'
            )
    chart_left = 600
    chart_right = 1024
    baseline = y0 + 332
    chart_top = y0 + 174
    chart_height = baseline - chart_top
    if weeks:
        max_week = max(1, max(weeks))
        parts.append(
            f'<text x="1024" y="{y0 + 142}" text-anchor="end" font-size="13.5" fill="{faint}">peak {_fmt_int(max_week)}/week</text>'
        )
        for fraction in (0.25, 0.5, 0.75, 1.0):
            y = baseline - chart_height * fraction
            parts.append(
                f'<line x1="{chart_left}" y1="{y:.1f}" x2="{chart_right}" y2="{y:.1f}" '
                f'stroke="{palette["rule"]}" stroke-opacity="0.055"/>'
            )
        parts.append(
            f'<line x1="{chart_left}" y1="{baseline}" x2="{chart_right}" y2="{baseline}" '
            f'stroke="{palette["rule"]}" stroke-opacity="0.18"/>'
        )
        step = (chart_right - chart_left) / len(weeks)
        bar_w = min(6.0, step * 0.72)
        for index, value in enumerate(weeks):
            x = chart_left + index * step + (step - bar_w) / 2
            bar_h = max(2.0, value / max_week * chart_height) if value else 1.5
            y = baseline - bar_h
            opacity = round(0.32 + 0.68 * (value / max_week), 3) if max_week else 0.32
            fill = accents[1] if index == len(weeks) - 1 else accents[0]
            parts.append(
                f'<rect x="{x:.2f}" y="{y:.1f}" width="{bar_w:.2f}" height="{bar_h:.1f}" rx="1.5" '
                f'fill="{fill}" fill-opacity="{opacity}" class="pulse-bar" '
                f'style="animation-delay:{index * 12}ms"/>'
            )
        parts.append(
            f'<text x="{chart_left}" y="{baseline + 22}" font-size="12.5" fill="{faint}">52w ago</text>'
            f'<text x="{chart_right}" y="{baseline + 22}" text-anchor="end" font-size="12.5" fill="{faint}">now</text>'
        )
        repo_count = int(data.get("participation_repos") or 0)
        if repo_count:
            parts.append(
                f'<text x="{(chart_left + chart_right) / 2:.1f}" y="{baseline + 22}" text-anchor="middle" '
                f'font-size="12.5" fill="{faint}">from {_fmt_int(repo_count)} repos</text>'
            )
    else:
        parts.append(
            f'<line x1="{chart_left}" y1="{baseline}" x2="{chart_right}" y2="{baseline}" '
            f'stroke="{palette["rule"]}" stroke-opacity="0.18"/>'
            f'<text x="{(chart_left + chart_right) / 2:.1f}" y="{y0 + 260}" text-anchor="middle" '
            f'font-size="15" fill="{faint}">Weekly activity is unavailable for this snapshot.</text>'
        )
    return parts, height


def render_dashboard_svg(data: dict[str, Any], theme: str = "dark") -> str:
    """Render the combined radar + pulse + signal sheet for one GitHub theme."""
    if theme not in PALETTES:
        raise ValueError(f"unknown theme: {theme}")
    palette = PALETTES[theme]
    width = 1080
    radar_parts, radar_height = _radar_section(data, palette, 0)
    pulse_y = radar_height
    pulse_parts, pulse_height = _pulse_section(data, palette, pulse_y)
    signal_y = pulse_y + pulse_height
    signal_parts, signal_height = _signal_section(data, palette, signal_y)
    height = signal_y + signal_height
    repos = data["top_repos"]
    names = ", ".join(f"{repo['name']} {repo['score']:.0f}" for repo in repos)
    updated = _fmt_date(data.get("updated_at"))
    desc = (
        f"Animated profile dashboard. Repository radar ranks {names} by weighted public GitHub "
        f"activity, freshness, completeness, traction, and theme. Pulse lists the newest public "
        f"pushes, release tags, and 52-week weekly public default-branch commit activity across "
        f"{_fmt_int(data.get('participation_repos', 0))} repositories. Shipping signal shows "
        f"{_fmt_int(data.get('repo_count'))} public repositories, {_fmt_int(data.get('total_stars'))} "
        f"stars, {_fmt_int(data.get('total_forks'))} forks, {_fmt_int(data.get('total_commits_90d'))} "
        f"commits in 90 days, weekly commits, and language mix. Updated {updated}."
    )
    parts = [
        _open_svg(
            width,
            height,
            f"Profile dashboard for {data.get('username', 'momokii')} ({theme})",
            desc,
            _style("1006px 88px"),
            theme,
        )
    ]
    defs = [
        f'<linearGradient id="bar-fill" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{palette["bar_start"]}"/>'
        f'<stop offset="1" stop-color="{palette["bar_end"]}"/></linearGradient>',
        f'<linearGradient id="bar-now" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{palette["bar_now_start"]}"/>'
        f'<stop offset="1" stop-color="{palette["bar_now_end"]}"/></linearGradient>',
    ]
    if float(palette.get("shine_opacity") or 0) > 0:
        defs.insert(
            0,
            f'<linearGradient id="radar-shine" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="{palette["shine"]}" stop-opacity="{palette["shine_opacity"]}"/>'
            f'<stop offset="1" stop-color="{palette["bg"]}" stop-opacity="0"/></linearGradient>',
        )
    parts.append("<defs>" + "".join(defs) + "</defs>")
    parts.append(f'<rect width="{width}" height="{height}" fill="{palette["bg"]}"/>')
    if float(palette.get("shine_opacity") or 0) > 0:
        parts.append(f'<rect width="{width}" height="{radar_height}" fill="url(#radar-shine)"/>')
    parts.extend(radar_parts)
    parts.append(
        f'<line x1="56" y1="{pulse_y}" x2="1024" y2="{pulse_y}" stroke="{palette["rule"]}" stroke-opacity="0.16"/>'
    )
    parts.extend(pulse_parts)
    parts.append(
        f'<line x1="56" y1="{signal_y}" x2="1024" y2="{signal_y}" stroke="{palette["rule"]}" stroke-opacity="0.16"/>'
    )
    parts.extend(signal_parts)
    parts.append("</svg>")
    return "".join(parts)
