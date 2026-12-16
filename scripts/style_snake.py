#!/usr/bin/env python3
"""Give Platane/snk contribution snakes the dashboard's theme background."""

from __future__ import annotations

import argparse
import os
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from profile_render import PALETTES  # noqa: E402

EMPTY_CELL = {"light": "#D8E5DE", "dark": "#12332F"}
CELL_BORDER = {"light": "#0B1E2214", "dark": "#F4F7F11F"}


def style_snake_svg(svg: str, theme: str) -> str:
    if theme not in PALETTES:
        raise ValueError(f"unknown theme: {theme}")
    match = re.search(r"<svg\b[^>]*>", svg, flags=re.I | re.S)
    if not match:
        raise ValueError("input is not an SVG document")
    open_tag = match.group(0)
    view_box = re.search(r'viewBox\s*=\s*"([^"]+)"', open_tag)
    if not view_box:
        raise ValueError("SVG is missing viewBox")
    parts = view_box.group(1).replace(",", " ").split()
    if len(parts) != 4:
        raise ValueError("SVG viewBox must have four values")
    x, y, width, height = parts
    for value in (x, y, width, height):
        float(value)
    body = svg[match.end() :]
    title = ""
    if not re.search(r"<title\b", body, flags=re.I):
        title = f"<title>{escape(f'Contribution snake ({theme})')}</title>"
    background = (
        f'<rect x="{x}" y="{y}" width="{width}" height="{height}" '
        f'fill="{PALETTES[theme]["bg"]}"/>'
    )
    override = (
        f"<style>:root{{--ce:{EMPTY_CELL[theme]};--c0:{EMPTY_CELL[theme]};"
        f"--cb:{CELL_BORDER[theme]};}}</style>"
    )
    closing = body.rfind("</svg>")
    if closing == -1:
        raise ValueError("SVG is missing closing tag")
    body = body[:closing] + override + body[closing:]
    result = svg[: match.end()] + title + background + body
    ET.fromstring(result)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--theme", choices=sorted(PALETTES), required=True)
    parser.add_argument("--remove-input", action="store_true")
    args = parser.parse_args(argv)

    result = style_snake_svg(args.input.read_text(encoding="utf-8"), args.theme)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    temp = args.output.with_name(args.output.name + ".tmp")
    temp.write_text(result, encoding="utf-8")
    os.replace(temp, args.output)
    if args.remove_input and args.input.resolve() != args.output.resolve():
        args.input.unlink()
    print(f"wrote {args.output} ({len(result.encode('utf-8'))} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
