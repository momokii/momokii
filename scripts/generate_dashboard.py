#!/usr/bin/env python3
"""Generate the theme-aware animated profile dashboard SVGs from public GitHub data."""

from __future__ import annotations

import argparse
import os
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from profile_data import (  # noqa: E402
    CONFIG_PATH,
    build_dashboard_data,
    load_config,
    parse_timestamp,
)
from profile_render import render_dashboard_svg  # noqa: E402

OUTPUT_FILES = {
    "light": "profile-dashboard-light.svg",
    "dark": "profile-dashboard-dark.svg",
}


def _write_atomic(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_name(path.name + ".tmp")
    temp_path.write_text(content, encoding="utf-8")
    os.replace(temp_path, path)


def validate_svg(content: str) -> None:
    if len(content.encode("utf-8")) > 500_000:
        raise ValueError("SVG exceeds GitHub's 500 KiB README rendering limit")
    lowered = content.lower()
    if "<script" in lowered or "javascript:" in lowered:
        raise ValueError("SVG contains forbidden active content")
    if "<foreignobject" in lowered:
        raise ValueError("SVG contains foreignObject")
    ET.fromstring(content)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=ROOT / "dist")
    parser.add_argument("--config", type=Path, default=CONFIG_PATH)
    parser.add_argument("--now", default=None, help="UTC ISO timestamp override (tests/preview)")
    args = parser.parse_args(argv)

    config = load_config(args.config)
    now = parse_timestamp(args.now) if args.now else datetime.now(timezone.utc)
    token = os.environ.get("GITHUB_TOKEN") or None
    data = build_dashboard_data(config, token, now)

    for theme, filename in OUTPUT_FILES.items():
        svg = render_dashboard_svg(data, theme)
        validate_svg(svg)
        _write_atomic(args.out_dir / filename, svg)
        print(f"wrote {args.out_dir / filename} ({len(svg.encode('utf-8'))} bytes)")

    print(
        f"repos={data['repo_count']} stars={data['total_stars']} forks={data['total_forks']} "
        f"commits_90d={data['total_commits_90d']} participation_repos={data['participation_repos']} "
        f"participation_total={data['participation_total']}"
    )
    print(
        "latest_ships="
        + ", ".join(
            ship["name"] + (f"@{ship['latest_release']['tag']}" if ship.get("latest_release") else "")
            for ship in data.get("latest_ships", [])
        )
    )
    print(f"languages={', '.join(item['name'] + ':' + str(item['count']) for item in data['languages'])}")
    for repo in data["top_repos"]:
        metrics = repo["metrics"]
        print(
            f"{repo['name']:24} score={repo['score']:5.1f} boost={repo['boost']:3.1f} "
            f"act={metrics['activity']:.2f} fresh={metrics['freshness']:.2f} "
            f"comp={metrics['completeness']:.2f} trac={metrics['traction']:.2f} "
            f"theme={metrics['theme']:.2f} commits={repo['commits_90d']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
