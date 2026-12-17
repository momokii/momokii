"""Fetch, score, and aggregate public GitHub data for the profile dashboard.

Pure-stdlib module. Importable in tests without network access: network
helpers are isolated at the bottom half of the file.
"""

from __future__ import annotations

import http.client
import json
import math
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

API_ROOT = "https://api.github.com"
USER_AGENT = "momokii-profile-dashboard"
DEFAULT_ACCEPT = "application/vnd.github+json"
RETRY_STATUSES = {429, 500, 502, 503, 504}

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "dashboard.json"


class ApiError(RuntimeError):
    """Raised when the GitHub API cannot be read safely."""


def load_config(path: Path | str | None = None) -> dict[str, Any]:
    path = Path(path) if path else CONFIG_PATH
    config = json.loads(path.read_text(encoding="utf-8"))
    weights = config.get("weights", {})
    required = {"activity", "freshness", "completeness", "traction", "theme"}
    if set(weights) != required:
        raise ValueError(f"weights must be exactly {sorted(required)}")
    total = sum(float(v) for v in weights.values())
    if not math.isclose(total, 1.0, abs_tol=1e-6):
        raise ValueError(f"weights must sum to 1.0, got {total}")
    for key in (
        "top_n",
        "activity_window_days",
        "weekly_window_weeks",
        "freshness_half_life_days",
        "activity_reference",
        "traction_saturation",
    ):
        if float(config[key]) <= 0:
            raise ValueError(f"{key} must be positive")
    if int(config.get("latest_ships", 0)) < 0:
        raise ValueError("latest_ships must be zero or positive")
    if int(config.get("participation_retries", 0)) < 0:
        raise ValueError("participation_retries must be zero or positive")
    return config


def parse_timestamp(value: str | None) -> datetime | None:
    if not value:
        return None
    text = str(value).strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _clean_text(value: Any, limit: int | None = None) -> str:
    if not isinstance(value, str):
        return ""
    cleaned = " ".join(value.replace("\r", " ").replace("\n", " ").split())
    if limit is not None and len(cleaned) > limit:
        cleaned = cleaned[: limit - 1].rstrip() + "…"
    return cleaned


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def freshness_score(pushed_at: datetime, now: datetime, half_life_days: float) -> float:
    days = max(0.0, (now - pushed_at).total_seconds() / 86400.0)
    return clamp(0.5 ** (days / half_life_days))


def activity_score(commits: int, reference: float) -> float:
    if commits <= 0:
        return 0.0
    return clamp(math.log1p(commits) / math.log1p(reference))


def traction_score(stars: int, forks: int, saturation: float) -> float:
    raw = max(0, stars) * 4 + max(0, forks) * 2
    if raw <= 0:
        return 0.0
    return clamp(math.log1p(raw) / math.log1p(saturation))


def completeness_score(repo: dict[str, Any]) -> float:
    score = 0.0
    if _clean_text(repo.get("description")):
        score += 0.35
    license_info = repo.get("license") or {}
    spdx = str(license_info.get("spdx_id") or "").upper()
    if spdx and spdx not in {"NOASSERTION", "OTHER"}:
        score += 0.25
    if _clean_text(repo.get("language")):
        score += 0.15
    if _clean_text(repo.get("homepage")):
        score += 0.10
    if repo.get("topics"):
        score += 0.05
    if float(repo.get("size") or 0) > 0:
        score += 0.10
    return clamp(score)


def theme_score(repo: dict[str, Any], keywords: list[str]) -> float:
    haystack = " ".join(
        [
            _clean_text(repo.get("name")),
            _clean_text(repo.get("description")),
            " ".join(str(t) for t in (repo.get("topics") or [])),
        ]
    ).lower()
    hits = sum(1 for keyword in keywords if keyword.lower() in haystack)
    return clamp(hits / 2.0)


def score_repo(
    repo: dict[str, Any],
    *,
    now: datetime,
    commits_90d: int,
    config: dict[str, Any],
) -> dict[str, Any]:
    pushed = parse_timestamp(repo.get("pushed_at")) or now
    metrics = {
        "activity": activity_score(commits_90d, config["activity_reference"]),
        "freshness": freshness_score(pushed, now, config["freshness_half_life_days"]),
        "completeness": completeness_score(repo),
        "traction": traction_score(
            int(repo.get("stargazers_count") or 0),
            int(repo.get("forks_count") or 0),
            config["traction_saturation"],
        ),
        "theme": theme_score(repo, config["theme_keywords"]),
    }
    weights = config["weights"]
    base = sum(metrics[key] * float(weights[key]) for key in metrics) * 100.0
    boost = float((config.get("curated_boost") or {}).get(repo["name"], 0.0))
    total = round(clamp(base + boost, 0.0, 100.0), 1)
    return {
        "name": repo["name"],
        "description": _clean_text(repo.get("description")),
        "language": _clean_text(repo.get("language")) or "Other",
        "stars": int(repo.get("stargazers_count") or 0),
        "forks": int(repo.get("forks_count") or 0),
        "pushed_at": pushed.isoformat().replace("+00:00", "Z"),
        "commits_90d": int(commits_90d),
        "metrics": {k: round(v, 4) for k, v in metrics.items()},
        "boost": round(boost, 2),
        "score": total,
        "html_url": repo.get("html_url", ""),
    }


def make_week_starts(now: datetime, weeks: int) -> list[datetime]:
    current_day = now.astimezone(timezone.utc).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    monday = current_day - timedelta(days=current_day.weekday())
    return [monday - timedelta(weeks=offset) for offset in range(weeks - 1, -1, -1)]


def bucket_weekly(dates: list[datetime], week_starts: list[datetime]) -> list[int]:
    buckets = [0] * len(week_starts)
    if not week_starts:
        return buckets
    start = week_starts[0]
    for date in dates:
        idx = (date.date() - start.date()).days // 7
        if 0 <= idx < len(buckets):
            buckets[idx] += 1
    return buckets


def language_mix(repos: list[dict[str, Any]], keep: int = 5) -> list[dict[str, Any]]:
    counts = Counter(
        _clean_text(repo.get("language")) or "Other"
        for repo in repos
        if bool(repo.get("language"))
    )
    unknown = sum(1 for repo in repos if not bool(repo.get("language")))
    if unknown:
        counts["Other"] += unknown
    ordered = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    top = ordered[:keep]
    rest = sum(count for _, count in ordered[keep:])
    result = [{"name": name, "count": count} for name, count in top]
    if rest:
        result.append({"name": "Other", "count": rest})
    total = sum(item["count"] for item in result)
    for item in result:
        item["share"] = round((item["count"] / total) if total else 0.0, 4)
    return result


def normalize_weekly(values: list[Any], length: int = 52) -> list[int]:
    """Clean non-negative weekly counts and align to the newest `length` weeks."""
    cleaned: list[int] = []
    for value in values:
        try:
            cleaned.append(max(0, int(value)))
        except (TypeError, ValueError):
            cleaned.append(0)
    if len(cleaned) >= length:
        return cleaned[-length:]
    return [0] * (length - len(cleaned)) + cleaned


def aggregate_participation(
    series_list: list[list[int] | None], length: int = 52
) -> list[int]:
    """Sum weekly participation arrays oldest-to-newest, padding short arrays left."""
    totals = [0] * length
    for values in series_list:
        if not values:
            continue
        aligned = normalize_weekly(values, length)
        for index, value in enumerate(aligned):
            totals[index] += value
    return totals


def timestamp_age(
    value: str | None, now: datetime, fallback: str | None = "recently"
) -> str | None:
    parsed = parse_timestamp(value)
    return relative_age(parsed, now) if parsed else fallback


def relative_age(then: datetime, now: datetime) -> str:
    seconds = max(0.0, (now - then).total_seconds())
    hours = seconds / 3600.0
    if hours < 1:
        return "just now"
    if hours < 24:
        return f"{int(hours)}h ago"
    days = hours / 24.0
    if days < 30:
        return f"{int(days)}d ago"
    months = days / 30.0
    if months < 12:
        return f"{int(months)}mo ago"
    return f"{int(days / 365.0)}y ago"


# ---------------------------------------------------------------------------
# GitHub API (network)
# ---------------------------------------------------------------------------


def _request(
    url: str,
    token: str | None = None,
    *,
    accept: str = DEFAULT_ACCEPT,
    allow: set[int] | None = None,
    retries: int = 3,
    timeout: int = 30,
) -> tuple[int, Any, bytes]:
    allow = allow or set()
    headers = {"User-Agent": USER_AGENT, "Accept": accept}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    last_error: Exception | None = None
    for attempt in range(retries + 1):
        request = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return response.status, response.headers, response.read()
        except urllib.error.HTTPError as exc:
            if exc.code in allow:
                return exc.code, exc.headers, exc.read()
            last_error = exc
            if exc.code not in RETRY_STATUSES or attempt >= retries:
                break
            retry_after = exc.headers.get("Retry-After")
            delay = float(retry_after) if retry_after and retry_after.isdigit() else 2**attempt
            time.sleep(min(delay, 10))
        except (urllib.error.URLError, TimeoutError, http.client.HTTPException) as exc:
            last_error = exc
            if attempt >= retries:
                break
            time.sleep(2**attempt)
    detail = ""
    if isinstance(last_error, urllib.error.HTTPError):
        try:
            detail = last_error.read().decode("utf-8", "replace")[:200]
        except Exception:
            detail = ""
    raise ApiError(f"GitHub API request failed: {url} ({last_error}) {detail}".strip())


def _get_json(url: str, token: str | None = None) -> Any:
    _, _, body = _request(url, token)
    return json.loads(body.decode("utf-8"))


def fetch_user(username: str, token: str | None = None) -> dict[str, Any]:
    return _get_json(f"{API_ROOT}/users/{urllib.parse.quote(username)}", token)


def fetch_repos(
    username: str,
    token: str | None = None,
    exclude: list[str] | None = None,
) -> list[dict[str, Any]]:
    exclude_set = {item.lower() for item in (exclude or [])}
    repos: list[dict[str, Any]] = []
    for page in range(1, 6):
        query = urllib.parse.urlencode(
            {"per_page": 100, "page": page, "sort": "pushed", "type": "owner"}
        )
        batch = _get_json(
            f"{API_ROOT}/users/{urllib.parse.quote(username)}/repos?{query}", token
        )
        if not isinstance(batch, list) or not batch:
            break
        for repo in batch:
            name = str(repo.get("name") or "")
            if not name:
                continue
            if str(repo.get("fork")) == "True" or repo.get("fork"):
                continue
            if repo.get("archived") or repo.get("private") or repo.get("disabled"):
                continue
            if name.lower() == username.lower() or name.lower() in exclude_set:
                continue
            repos.append(repo)
        if len(batch) < 100:
            break
    return repos


def fetch_commit_count(
    full_name: str,
    token: str | None,
    since: datetime,
) -> int:
    since_iso = since.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    query = urllib.parse.urlencode({"since": since_iso, "per_page": 1})
    status, headers, body = _request(
        f"{API_ROOT}/repos/{full_name}/commits?{query}",
        token,
        allow={404, 409},
    )
    if status in {404, 409}:
        return 0
    link = headers.get("Link", "") if headers else ""
    match = re.search(r'[?&]page=(\d+)>;\s*rel="last"', link)
    if match:
        return int(match.group(1))
    try:
        data = json.loads(body.decode("utf-8")) if body else []
    except json.JSONDecodeError:
        return 0
    if isinstance(data, list):
        return len(data)
    return 0


def fetch_commit_dates(
    full_name: str,
    token: str | None,
    since: datetime,
    until: datetime,
    *,
    max_pages: int = 5,
) -> list[datetime]:
    dates: list[datetime] = []
    since_iso = since.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    until_iso = until.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    for page in range(1, max_pages + 1):
        query = urllib.parse.urlencode(
            {"since": since_iso, "until": until_iso, "per_page": 100, "page": page}
        )
        status, _, body = _request(
            f"{API_ROOT}/repos/{full_name}/commits?{query}",
            token,
            allow={404, 409},
        )
        if status in {404, 409} or not body:
            break
        try:
            data = json.loads(body.decode("utf-8"))
        except json.JSONDecodeError:
            break
        if not isinstance(data, list) or not data:
            break
        for item in data:
            commit = item.get("commit") or {}
            raw_date = (commit.get("committer") or {}).get("date") or (
                commit.get("author") or {}
            ).get("date")
            parsed = parse_timestamp(raw_date)
            if parsed and since <= parsed <= until:
                dates.append(parsed)
        if len(data) < 100:
            break
    return dates


def fetch_participation(
    full_name: str,
    token: str | None,
    *,
    retries: int = 2,
    retry_delay: float = 1.0,
) -> list[int] | None:
    """Return 52 weekly commit counts, or None when the stats endpoint is unavailable."""
    url = f"{API_ROOT}/repos/{full_name}/stats/participation"
    for attempt in range(retries + 1):
        try:
            status, headers, body = _request(url, token, allow={403, 404, 409})
        except ApiError:
            return None
        if status == 403:
            retry_after = headers.get("Retry-After") if headers else None
            remaining = headers.get("X-RateLimit-Remaining") if headers else None
            if retry_after or remaining == "0":
                if attempt >= retries:
                    raise ApiError(
                        f"GitHub rate limit while reading participation for {full_name}"
                    )
                delay = float(retry_after) if retry_after and retry_after.isdigit() else 60.0
                time.sleep(delay)
                continue
            return None
        if status in {404, 409}:
            return None
        if status == 202:
            if attempt >= retries:
                return None
            time.sleep(retry_delay * (attempt + 1))
            continue
        if status != 200:
            return None
        try:
            payload = json.loads(body.decode("utf-8"))
        except json.JSONDecodeError:
            return None
        values = payload.get("all") if isinstance(payload, dict) else None
        if not isinstance(values, list):
            return None
        return normalize_weekly(values, 52)
    return None


def fetch_latest_release(
    full_name: str,
    token: str | None,
) -> dict[str, Any] | None:
    """Return the newest published non-draft release (including prereleases), or None."""
    try:
        status, _, body = _request(
            f"{API_ROOT}/repos/{full_name}/releases?per_page=5",
            token,
            allow={403, 404, 409},
        )
    except ApiError:
        return None
    if status != 200 or not body:
        return None
    try:
        releases = json.loads(body.decode("utf-8"))
    except json.JSONDecodeError:
        return None
    if not isinstance(releases, list):
        return None
    for release in releases:
        if not isinstance(release, dict) or release.get("draft"):
            continue
        tag = _clean_text(release.get("tag_name") or release.get("name"), 40)
        if tag:
            return {
                "tag": tag,
                "name": _clean_text(release.get("name"), 80),
                "published_at": release.get("published_at"),
            }
    return None


def build_dashboard_data(
    config: dict[str, Any],
    token: str | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    username = config["username"]
    user = fetch_user(username, token)
    raw_repos = fetch_repos(username, token, config.get("exclude_repos"))
    if not raw_repos:
        raise ApiError("No public repositories returned for the profile")

    since_activity = now - timedelta(days=int(config["activity_window_days"]))
    participation_retries = int(config.get("participation_retries", 1))
    scored: list[dict[str, Any]] = []
    participation_series: list[list[int]] = []
    for repo in raw_repos:
        commits_90d = fetch_commit_count(repo["full_name"], token, since_activity)
        scored.append(score_repo(repo, now=now, commits_90d=commits_90d, config=config))
        series = fetch_participation(
            repo["full_name"], token, retries=participation_retries
        )
        if series is not None:
            participation_series.append(series)
    scored.sort(key=lambda item: (-item["score"], item["name"].lower()))
    top_n = min(int(config["top_n"]), len(scored))
    top_repos = scored[:top_n]

    participation_weeks = (
        aggregate_participation(participation_series) if participation_series else []
    )
    latest_ship_count = max(0, int(config.get("latest_ships", 5)))
    by_push = sorted(
        (item for item in scored if item["pushed_at"]),
        key=lambda item: item["pushed_at"],
        reverse=True,
    )[:latest_ship_count]
    latest_ships: list[dict[str, Any]] = []
    for item in by_push:
        ship = dict(item)
        ship["age"] = timestamp_age(item.get("pushed_at"), now) or "recently"
        release = fetch_latest_release(f"{username}/{item['name']}", token)
        if release is not None:
            release["age"] = timestamp_age(release.get("published_at"), now, None)
        ship["latest_release"] = release
        latest_ships.append(ship)

    week_starts = make_week_starts(now, int(config["weekly_window_weeks"]))
    for repo in top_repos:
        dates = fetch_commit_dates(
            f"{username}/{repo['name']}", token, week_starts[0], now
        )
        repo["weekly"] = bucket_weekly(dates, week_starts)

    weekly_totals = [
        sum(int(repo["weekly"][idx]) for repo in top_repos)
        for idx in range(len(week_starts))
    ]

    total_commits = sum(item["commits_90d"] for item in scored)
    latest = max(
        (item for item in scored if item["pushed_at"]),
        key=lambda item: item["pushed_at"],
        default=None,
    )
    latest_push = None
    if latest:
        latest_push = {
            "name": latest["name"],
            "age": timestamp_age(latest["pushed_at"], now) or "recently",
            "pushed_at": latest["pushed_at"],
        }

    mix = language_mix(raw_repos)
    return {
        "username": username,
        "updated_at": now.isoformat().replace("+00:00", "Z"),
        "repo_count": len(raw_repos),
        "follower_count": int(user.get("followers") or 0),
        "total_stars": sum(item["stars"] for item in scored),
        "total_forks": sum(item["forks"] for item in scored),
        "total_commits_90d": total_commits,
        "participation_weeks": participation_weeks,
        "participation_repos": len(participation_series),
        "participation_total": sum(participation_weeks),
        "latest_push": latest_push,
        "latest_ships": latest_ships,
        "top_repos": top_repos,
        "week_starts": [week.isoformat().replace("+00:00", "Z") for week in week_starts],
        "weekly_totals": weekly_totals,
        "languages": mix,
        "top_language": mix[0]["name"] if mix else "Other",
        "weights": config["weights"],
        "activity_window_days": int(config["activity_window_days"]),
        "weekly_window_weeks": int(config["weekly_window_weeks"]),
    }
