"""Offline tests for the profile dashboard generator. No network calls."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import generate_dashboard  # noqa: E402
import profile_data as data_mod  # noqa: E402
import profile_render as render_mod  # noqa: E402
import style_snake  # noqa: E402

NOW = datetime(2026, 12, 16, 6, 0, tzinfo=timezone.utc)


def _fixture_data() -> dict:
    repos = [
        {
            "name": "kevelry",
            "description": "Self-hosted CVE intelligence with replayable snapshots.",
            "language": "TypeScript",
            "stars": 3,
            "forks": 1,
            "pushed_at": "2026-12-15T06:00:00Z",
            "commits_90d": 200,
            "metrics": {"activity": 1.0, "freshness": 0.98, "completeness": 0.85, "traction": 0.79, "theme": 1.0},
            "boost": 2.0,
            "score": 83.6,
            "html_url": "https://github.com/momokii/kevelry",
            "weekly": [1, 2, 0, 3, 4, 2, 1, 5, 3, 2, 4, 6],
        },
        {
            "name": "boxbox-replay",
            "description": "Formula 1 telemetry race-replay data-visualization <script>alert(1)</script> & more",
            "language": "TypeScript",
            "stars": 0,
            "forks": 0,
            "pushed_at": "2026-12-05T06:00:00Z",
            "commits_90d": 186,
            "metrics": {"activity": 0.99, "freshness": 0.88, "completeness": 0.85, "traction": 0.0, "theme": 1.0},
            "boost": 0.0,
            "score": 79.2,
            "html_url": "https://github.com/momokii/boxbox-replay",
            "weekly": [0, 1, 2, 1, 0, 3, 2, 1, 4, 2, 1, 0],
        },
        {
            "name": "shirudo-poc",
            "description": "",
            "language": "Shell",
            "stars": 0,
            "forks": 0,
            "pushed_at": "2026-12-13T06:00:00Z",
            "commits_90d": 59,
            "metrics": {"activity": 0.77, "freshness": 0.97, "completeness": 0.85, "traction": 0.0, "theme": 1.0},
            "boost": 1.5,
            "score": 76.0,
            "html_url": "https://github.com/momokii/shirudo-poc",
            "weekly": [0, 0, 1, 0, 2, 1, 0, 3, 1, 0, 2, 1],
        },
    ]
    while len(repos) < 6:
        idx = len(repos) + 1
        repos.append(
            {
                "name": f"test-repo-{idx}",
                "description": "One small tool for testing the radar.",
                "language": "Go",
                "stars": 0,
                "forks": 0,
                "pushed_at": "2026-11-01T06:00:00Z",
                "commits_90d": idx * 10,
                "metrics": {"activity": 0.5, "freshness": 0.5, "completeness": 0.7, "traction": 0.0, "theme": 0.5},
                "boost": 0.0,
                "score": 50.0 - idx,
                "html_url": f"https://github.com/momokii/test-repo-{idx}",
                "weekly": [1] * 12,
            }
        )
    week_starts = [
        (NOW - timedelta(weeks=11 - idx)).replace(hour=0, minute=0, second=0, microsecond=0).isoformat().replace("+00:00", "Z")
        for idx in range(12)
    ]
    latest_ships = [
        {
            "name": "kevelry",
            "description": "Self-hosted CVE intelligence with replayable snapshots.",
            "language": "TypeScript",
            "pushed_at": "2026-12-15T06:00:00Z",
            "age": "1d ago",
            "latest_release": {"tag": "v1.2.0", "name": "v1.2.0", "published_at": "2026-12-10T00:00:00Z", "age": "6d ago"},
        },
        {
            "name": "boxbox-replay",
            "description": "Formula 1 telemetry race-replay data-visualization <script>alert(1)</script> & more",
            "language": "TypeScript",
            "pushed_at": "2026-12-05T06:00:00Z",
            "age": "11d ago",
            "latest_release": None,
        },
        {
            "name": "shirudo-poc",
            "description": "",
            "language": "Shell",
            "pushed_at": "2026-12-13T06:00:00Z",
            "age": "3d ago",
            "latest_release": None,
        },
    ]
    return {
        "username": "momokii",
        "updated_at": NOW.isoformat().replace("+00:00", "Z"),
        "repo_count": 77,
        "follower_count": 5,
        "total_stars": 9,
        "total_forks": 4,
        "total_commits_90d": 1314,
        "participation_weeks": [idx % 9 + (idx // 13) for idx in range(52)],
        "participation_repos": 77,
        "participation_total": sum(idx % 9 + (idx // 13) for idx in range(52)),
        "latest_push": {"name": "artex-lab-setup", "age": "3h ago", "pushed_at": "2026-12-16T03:20:00Z"},
        "latest_ships": latest_ships,
        "top_repos": repos,
        "week_starts": week_starts,
        "weekly_totals": [2, 5, 8, 6, 9, 8, 5, 14, 10, 7, 11, 9],
        "languages": [
            {"name": "Go", "count": 16, "share": 0.21},
            {"name": "JavaScript", "count": 13, "share": 0.17},
            {"name": "TypeScript", "count": 9, "share": 0.12},
            {"name": "Python", "count": 8, "share": 0.10},
            {"name": "HTML", "count": 7, "share": 0.09},
            {"name": "Other", "count": 24, "share": 0.31},
        ],
        "top_language": "Go",
        "weights": {"activity": 0.30, "freshness": 0.20, "completeness": 0.20, "traction": 0.15, "theme": 0.15},
        "activity_window_days": 90,
        "weekly_window_weeks": 12,
    }


class ScoringTests(unittest.TestCase):
    def setUp(self) -> None:
        self.config = data_mod.load_config()

    def test_config_weights_sum_to_one(self) -> None:
        self.assertAlmostEqual(sum(self.config["weights"].values()), 1.0)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bad.json"
            path.write_text('{"weights": {"activity": 1}, "top_n": 6, "activity_window_days": 90, "weekly_window_weeks": 12, "freshness_half_life_days": 60, "activity_reference": 200, "traction_saturation": 30}')
            with self.assertRaises(ValueError):
                data_mod.load_config(path)

    def test_freshness_halves_at_half_life(self) -> None:
        self.assertEqual(data_mod.freshness_score(NOW, NOW, 60), 1.0)
        self.assertAlmostEqual(data_mod.freshness_score(NOW - timedelta(days=60), NOW, 60), 0.5)
        self.assertEqual(data_mod.freshness_score(NOW + timedelta(days=1), NOW, 60), 1.0)

    def test_activity_and_traction_are_bounded(self) -> None:
        self.assertEqual(data_mod.activity_score(0, 200), 0.0)
        self.assertEqual(data_mod.activity_score(200, 200), 1.0)
        self.assertEqual(data_mod.activity_score(1000, 200), 1.0)
        self.assertEqual(data_mod.traction_score(0, 0, 30), 0.0)
        self.assertGreater(data_mod.traction_score(3, 1, 30), 0.7)
        self.assertEqual(data_mod.traction_score(1000, 1000, 30), 1.0)

    def test_completeness_and_theme(self) -> None:
        full = {
            "description": "A thing",
            "license": {"spdx_id": "MIT"},
            "language": "Go",
            "homepage": "https://example.test",
            "topics": ["security"],
            "size": 10,
        }
        self.assertEqual(data_mod.completeness_score(full), 1.0)
        self.assertEqual(data_mod.completeness_score({}), 0.0)
        noassertion = dict(full, license={"spdx_id": "NOASSERTION"})
        self.assertAlmostEqual(data_mod.completeness_score(noassertion), 0.75)
        self.assertEqual(data_mod.theme_score({"description": "self-hosted CVE tool"}, self.config["theme_keywords"]), 1.0)
        self.assertEqual(data_mod.theme_score({"description": "lab tool"}, self.config["theme_keywords"]), 0.5)
        self.assertEqual(data_mod.theme_score({"description": "nothing"}, self.config["theme_keywords"]), 0.0)

    def test_score_repo_with_boost(self) -> None:
        repo = {
            "name": "kevelry",
            "description": "Self-hosted CVE intelligence",
            "language": "TypeScript",
            "license": {"spdx_id": "Apache-2.0"},
            "size": 1200,
            "stargazers_count": 0,
            "forks_count": 0,
            "pushed_at": NOW.isoformat().replace("+00:00", "Z"),
        }
        scored = data_mod.score_repo(repo, now=NOW, commits_90d=200, config=self.config)
        self.assertEqual(scored["score"], 84.0)
        self.assertEqual(scored["boost"], 2.0)
        self.assertEqual(scored["metrics"]["activity"], 1.0)

    def test_week_bucketing(self) -> None:
        starts = data_mod.make_week_starts(NOW, 3)
        self.assertEqual(len(starts), 3)
        self.assertTrue(all(start.weekday() == 0 for start in starts))
        dates = [starts[0], starts[0] + timedelta(days=6), starts[1], starts[2] + timedelta(days=1)]
        self.assertEqual(data_mod.bucket_weekly(dates, starts), [2, 1, 1])
        self.assertEqual(data_mod.bucket_weekly([starts[0] - timedelta(days=8)], starts), [0, 0, 0])

    def test_language_mix_sums_and_buckets_other(self) -> None:
        repos = [{"language": "Go"}, {"language": "Go"}, {"language": "Rust"}, {"language": None}, {"language": "Python"}]
        mix = data_mod.language_mix(repos, keep=2)
        self.assertEqual(mix[0], {"name": "Go", "count": 2, "share": 0.4})
        self.assertEqual(sum(item["count"] for item in mix), 5)
        self.assertIn("Other", [item["name"] for item in mix])
        self.assertAlmostEqual(sum(item["share"] for item in mix), 1.0)

    def test_relative_age(self) -> None:
        self.assertEqual(data_mod.relative_age(NOW - timedelta(minutes=30), NOW), "just now")
        self.assertEqual(data_mod.relative_age(NOW - timedelta(hours=5), NOW), "5h ago")
        self.assertEqual(data_mod.relative_age(NOW - timedelta(days=3), NOW), "3d ago")
        self.assertEqual(data_mod.relative_age(NOW - timedelta(days=75), NOW), "2mo ago")


class ParticipationAndReleaseTests(unittest.TestCase):
    def test_aggregate_participation_pads_and_sums(self) -> None:
        result = data_mod.aggregate_participation([[1, 2], None, [3, 4, 5]], length=4)
        self.assertEqual(result, [0, 3, 5, 7])
        self.assertEqual(len(data_mod.aggregate_participation([], length=52)), 52)

    def test_fetch_participation_parses_and_pads(self) -> None:
        body = json.dumps({"all": [1, 2, 3]}).encode()
        with mock.patch.object(data_mod, "_request", return_value=(200, {}, body)):
            values = data_mod.fetch_participation("momokii/kevelry", None)
        self.assertEqual(len(values), 52)
        self.assertEqual(values[-3:], [1, 2, 3])
        self.assertEqual(values[0], 0)

    def test_fetch_participation_returns_none_for_forbidden_or_202(self) -> None:
        with mock.patch.object(data_mod, "_request", return_value=(403, {}, b'{}')):
            self.assertIsNone(data_mod.fetch_participation("momokii/x", None))
        with mock.patch.object(
            data_mod, "_request", return_value=(403, {"X-RateLimit-Remaining": "0"}, b'{}')
        ):
            with self.assertRaises(data_mod.ApiError):
                data_mod.fetch_participation("momokii/x", None, retries=0)
        with mock.patch.object(data_mod, "_request", return_value=(202, {}, b"")):
            with mock.patch.object(data_mod.time, "sleep"):
                self.assertIsNone(data_mod.fetch_participation("momokii/x", None, retries=0))
        body = json.dumps({"all": [4] * 52}).encode()
        with mock.patch.object(
            data_mod,
            "_request",
            side_effect=[(202, {}, b""), (200, {}, body)],
        ) as request, mock.patch.object(data_mod.time, "sleep") as sleep:
            values = data_mod.fetch_participation("momokii/x", None, retries=1)
        self.assertEqual(values, [4] * 52)
        self.assertEqual(request.call_count, 2)
        sleep.assert_called_once()
        with mock.patch.object(
            data_mod,
            "_request",
            side_effect=[(403, {"X-RateLimit-Remaining": "0"}, b""), (200, {}, body)],
        ) as request, mock.patch.object(data_mod.time, "sleep") as sleep:
            values = data_mod.fetch_participation("momokii/x", None, retries=1)
        self.assertEqual(values, [4] * 52)
        self.assertEqual(request.call_count, 2)
        sleep.assert_called_once()

    def test_fetch_latest_release_filters_drafts_and_handles_prereleases(self) -> None:
        body = json.dumps(
            [
                {"tag_name": "v0-draft", "draft": True},
                {"tag_name": "v2.0.0-rc1", "name": "RC", "draft": False, "prerelease": True, "published_at": "2026-12-01T00:00:00Z"},
                {"tag_name": "v1.0.0", "name": "First stable", "draft": False, "published_at": "2026-11-01T00:00:00Z"},
            ]
        ).encode()
        with mock.patch.object(data_mod, "_request", return_value=(200, {}, body)) as request:
            release = data_mod.fetch_latest_release("momokii/relay-nest", None)
        self.assertEqual(release["tag"], "v2.0.0-rc1")
        self.assertEqual(release["name"], "RC")
        self.assertIn("/releases?per_page=5", request.call_args.args[0])
        drafts_only = json.dumps([{"tag_name": "v0", "draft": True}]).encode()
        with mock.patch.object(data_mod, "_request", return_value=(200, {}, drafts_only)):
            self.assertIsNone(data_mod.fetch_latest_release("momokii/x", None))
        with mock.patch.object(data_mod, "_request", return_value=(404, {}, b"")):
            self.assertIsNone(data_mod.fetch_latest_release("momokii/none", None))


class BuildDataTests(unittest.TestCase):
    def test_build_dashboard_data_includes_participation_and_latest_ships(self) -> None:
        repos = [
            {
                "name": "alpha",
                "full_name": "momokii/alpha",
                "description": "Self-hosted security lab",
                "language": "Go",
                "license": {"spdx_id": "MIT"},
                "size": 100,
                "stargazers_count": 1,
                "forks_count": 0,
                "pushed_at": "2026-12-15T06:00:00Z",
                "html_url": "https://github.com/momokii/alpha",
            },
            {
                "name": "beta",
                "full_name": "momokii/beta",
                "description": "",
                "language": "Python",
                "license": None,
                "size": 20,
                "stargazers_count": 0,
                "forks_count": 2,
                "pushed_at": "2026-12-10T06:00:00Z",
                "html_url": "https://github.com/momokii/beta",
            },
        ]
        config = data_mod.load_config()
        with (
            mock.patch.object(data_mod, "fetch_user", return_value={"followers": 5}),
            mock.patch.object(data_mod, "fetch_repos", return_value=repos),
            mock.patch.object(data_mod, "fetch_commit_count", side_effect=[12, 3]),
            mock.patch.object(data_mod, "fetch_participation", return_value=[1] * 52),
            mock.patch.object(data_mod, "fetch_commit_dates", return_value=[]),
            mock.patch.object(
                data_mod,
                "fetch_latest_release",
                return_value={"tag": "v1.0.0", "name": "v1.0.0", "published_at": None},
            ),
        ):
            data = data_mod.build_dashboard_data(config, now=NOW)
        self.assertEqual(data["participation_weeks"], [2] * 52)
        self.assertEqual(data["participation_repos"], 2)
        self.assertEqual(data["participation_total"], 104)
        self.assertEqual(data["total_forks"], 2)
        self.assertEqual(len(data["top_repos"]), 2)
        self.assertEqual(len(data["top_repos"][0]["weekly"]), 12)
        self.assertEqual([ship["name"] for ship in data["latest_ships"]], ["alpha", "beta"])
        self.assertEqual(data["latest_ships"][0]["latest_release"]["tag"], "v1.0.0")
        self.assertEqual(data["latest_ships"][0]["age"], "1d ago")
        self.assertIsNone(data["latest_ships"][0]["latest_release"]["age"])


class ApiParsingTests(unittest.TestCase):
    def test_fetch_repos_filters_forks_archived_excluded_and_self(self) -> None:
        batch = [
            {"name": "kevelry", "full_name": "momokii/kevelry"},
            {"name": "forked", "fork": True},
            {"name": "old", "archived": True},
            {"name": "momokii"},
            {"name": "skip-me"},
        ]
        with mock.patch.object(data_mod, "_get_json", return_value=batch):
            repos = data_mod.fetch_repos("momokii", exclude=["skip-me"])
        self.assertEqual([repo["name"] for repo in repos], ["kevelry"])

    def test_commit_count_uses_last_link_page(self) -> None:
        headers = {"Link": '<https://api.github.com/x?page=2>; rel="next", <https://api.github.com/x?page=7>; rel="last"'}
        with mock.patch.object(data_mod, "_request", return_value=(200, headers, b"[]")):
            self.assertEqual(data_mod.fetch_commit_count("momokii/kevelry", None, NOW), 7)
        with mock.patch.object(data_mod, "_request", return_value=(200, {}, b'[{"sha": "a"}]')):
            self.assertEqual(data_mod.fetch_commit_count("momokii/kevelry", None, NOW), 1)
        with mock.patch.object(data_mod, "_request", return_value=(409, {}, b"")):
            self.assertEqual(data_mod.fetch_commit_count("momokii/empty", None, NOW), 0)


class RenderTests(unittest.TestCase):
    def test_dashboard_light_svg_is_valid_and_matches_header(self) -> None:
        svg = render_mod.render_dashboard_svg(_fixture_data(), "light")
        ET.fromstring(svg)
        self.assertNotIn("<script", svg.lower())
        self.assertNotIn("javascript:", svg.lower())
        self.assertIn('data-theme="light"', svg)
        self.assertIn('fill="#EDF2EE"', svg)
        self.assertIn("Repository radar", svg)
        self.assertIn("Shipping signal", svg)
        self.assertIn("kevelry", svg)
        self.assertIn("&lt;script&gt;", svg)
        self.assertIn("30% activity", svg)
        self.assertIn("No description yet.", svg)
        self.assertIn("1,314", svg)
        self.assertIn("Latest push: artex-lab-setup (3h ago)", svg)
        self.assertIn("Pulse", svg)
        self.assertIn("Recent ships", svg)
        self.assertIn("52-week commit activity", svg)
        self.assertIn("52-week total:", svg)
        self.assertIn("from 77 repos", svg)
        self.assertIn("release v1.2.0 (6d ago)", svg)
        self.assertIn("stars earned", svg)
        self.assertIn(">4</text>", svg)
        self.assertIn("forks", svg)
        self.assertIn("weekly public default-branch", svg)
        self.assertEqual(svg.count('class="score-bar"'), 6)
        self.assertEqual(svg.count('class="week-bar"'), 12)
        self.assertEqual(svg.count('class="pulse-bar"'), 52)
        self.assertIn("prefers-reduced-motion", svg)
        self.assertNotIn("infinite", svg)

    def test_dashboard_dark_svg_is_valid(self) -> None:
        svg = render_mod.render_dashboard_svg(_fixture_data(), "dark")
        ET.fromstring(svg)
        self.assertIn('data-theme="dark"', svg)
        self.assertIn('fill="#091B1C"', svg)
        self.assertIn("#7AD8C0", svg)
        self.assertNotIn("http://", svg.replace('xmlns="http://www.w3.org/2000/svg"', ""))
        self.assertNotIn("https://", svg)

    def test_unknown_theme_rejected(self) -> None:
        with self.assertRaises(ValueError):
            render_mod.render_dashboard_svg(_fixture_data(), "sepia")

    def test_dashboard_handles_missing_participation(self) -> None:
        data = _fixture_data()
        data["participation_weeks"] = []
        data["participation_repos"] = 0
        data["participation_total"] = 0
        svg = render_mod.render_dashboard_svg(data, "light")
        ET.fromstring(svg)
        self.assertIn("Weekly activity is unavailable for this snapshot.", svg)
        self.assertIn("52-week activity unavailable", svg)
        self.assertEqual(svg.count('class="pulse-bar"'), 0)

    def test_theme_palette_contrast(self) -> None:
        def luminance(value: str) -> float:
            value = value.lstrip("#")
            channels = [int(value[idx : idx + 2], 16) / 255 for idx in (0, 2, 4)]
            def linear(channel: float) -> float:
                return channel / 12.92 if channel <= 0.03928 else ((channel + 0.055) / 1.055) ** 2.4
            r, g, b = [linear(channel) for channel in channels]
            return 0.2126 * r + 0.7152 * g + 0.0722 * b

        def contrast(fg: str, bg: str) -> float:
            high, low = sorted((luminance(fg), luminance(bg)), reverse=True)
            return (high + 0.05) / (low + 0.05)

        for theme, palette in render_mod.PALETTES.items():
            bg = palette["bg"]
            for key in ("text", "body", "muted", "faint"):
                self.assertGreaterEqual(contrast(palette[key], bg), 4.5, f"{theme} {key}")
            for accent in palette["accents"]:
                self.assertGreaterEqual(contrast(accent, bg), 4.5, f"{theme} {accent}")

    def test_validate_svg_rejects_script(self) -> None:
        with self.assertRaises(ValueError):
            generate_dashboard.validate_svg('<svg xmlns="http://www.w3.org/2000/svg"><script>1</script></svg>')
        with self.assertRaises(ValueError):
            generate_dashboard.validate_svg('<svg xmlns="http://www.w3.org/2000/svg"><foreignObject/></svg>')

    def test_generated_svg_is_under_readme_limit(self) -> None:
        data = _fixture_data()
        for theme in ("light", "dark"):
            self.assertLess(len(render_mod.render_dashboard_svg(data, theme).encode()), 500_000)


class SnakeStyleTests(unittest.TestCase):
    RAW = '<svg viewBox="-16 -32 880 192" xmlns="http://www.w3.org/2000/svg"><desc>Generated with https://github.com/Platane/snk</desc><style>:root{--ce:#ebedf0}</style><rect class="c"/></svg>'

    def test_style_snake_adds_theme_background_and_override(self) -> None:
        light = style_snake.style_snake_svg(self.RAW, "light")
        dark = style_snake.style_snake_svg(self.RAW, "dark")
        ET.fromstring(light)
        ET.fromstring(dark)
        self.assertIn('<title>Contribution snake (light)</title>', light)
        self.assertIn('<rect x="-16" y="-32" width="880" height="192" fill="#EDF2EE"/>', light)
        self.assertIn('<rect x="-16" y="-32" width="880" height="192" fill="#091B1C"/>', dark)
        self.assertIn('--ce:#D8E5DE', light)
        self.assertIn('--ce:#12332F', dark)
        self.assertIn('Generated with https://github.com/Platane/snk', light)
        self.assertNotIn('<script', light.lower())

    def test_style_snake_rejects_bad_input(self) -> None:
        with self.assertRaises(ValueError):
            style_snake.style_snake_svg("not svg", "light")
        with self.assertRaises(ValueError):
            style_snake.style_snake_svg(self.RAW, "sepia")
        with self.assertRaises(ValueError):
            style_snake.style_snake_svg('<svg xmlns="http://www.w3.org/2000/svg"/>', "light")


if __name__ == "__main__":
    unittest.main()
