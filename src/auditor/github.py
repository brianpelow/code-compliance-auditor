"""GitHub REST client for collecting a repository snapshot.

Read-only. Repository metadata and the file tree come from the REST API.
File contents come from raw.githubusercontent.com, which does not count
against the API rate limit. A token is optional and only raises rate limits.

A file the tree lists but that cannot be read is an error, never an absence:
grading a throttled read as a missing file would produce a wrong grade.
"""

from __future__ import annotations

import os
import time
from urllib.parse import quote

import httpx

from auditor.models import RepoSnapshot

API = "https://api.github.com"
RAW = "https://raw.githubusercontent.com"

# How long a run will wait for the API rate limit to reset before giving up.
MAX_RATE_LIMIT_WAIT_SECONDS = 65 * 60
RAW_ATTEMPTS = 3


class FetchError(RuntimeError):
    """A file the tree lists could not be read."""

# Files worth reading in full, because rules inspect their contents.
KEY_FILES = [
    "README.md",
    "LICENSE",
    "LICENSE.md",
    "CHANGELOG.md",
    "CONTRIBUTING.md",
    "SECURITY.md",
    "pyproject.toml",
    "requirements.txt",
    "setup.py",
    "package.json",
    ".gitignore",
    ".github/CODEOWNERS",
    "CODEOWNERS",
    "docs/CODEOWNERS",
]

MAX_SOURCE_FILES = 25
MAX_DOC_FILES = 15
MAX_WORKFLOW_FILES = 20
SOURCE_SUFFIXES = (".py", ".js", ".ts", ".go", ".rb", ".java")

SKIP_DIR_PARTS = (
    "node_modules/",
    ".venv/",
    "venv/",
    "dist/",
    "build/",
    "site-packages/",
    "vendor/",
    ".git/",
)


def _headers() -> dict[str, str]:
    headers = {"Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN", "")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _rate_limit_wait(response: httpx.Response, now: float) -> float | None:
    """Seconds to wait if this response is a rate-limit refusal, else None."""
    if response.status_code not in (403, 429):
        return None
    retry_after = response.headers.get("retry-after")
    if retry_after and retry_after.isdigit():
        return float(retry_after)
    if response.headers.get("x-ratelimit-remaining") == "0":
        reset = response.headers.get("x-ratelimit-reset", "")
        if reset.isdigit():
            return max(0.0, float(reset) - now) + 5.0
    return None


def api_get(client: httpx.Client, url: str, *, sleep=time.sleep, clock=time.time, **kwargs):
    """GET that waits out a rate-limit refusal instead of failing.

    Waits at most MAX_RATE_LIMIT_WAIT_SECONDS in total. Any other response,
    including other errors, is returned to the caller unchanged.
    """
    waited = 0.0
    while True:
        r = client.get(url, **kwargs)
        wait = _rate_limit_wait(r, clock())
        if wait is None or waited + wait > MAX_RATE_LIMIT_WAIT_SECONDS:
            return r
        print(f"[github] rate limited, waiting {int(wait)}s for reset", flush=True)
        sleep(wait)
        waited += wait


def _is_skippable(path: str) -> bool:
    return any(part in path for part in SKIP_DIR_PARTS)


def fetch_snapshot(owner: str, name: str, timeout: float = 20.0) -> RepoSnapshot:
    """Collect a repository snapshot. Raises on network or 404 errors."""
    snap = RepoSnapshot(owner=owner, name=name)

    with (
        httpx.Client(timeout=timeout, headers=_headers()) as client,
        httpx.Client(timeout=timeout, follow_redirects=True) as raw,
    ):
        meta = api_get(client, f"{API}/repos/{owner}/{name}")
        meta.raise_for_status()
        data = meta.json()
        snap.default_branch = data.get("default_branch") or "main"
        snap.description = data.get("description") or ""
        snap.topics = data.get("topics") or []
        snap.archived = bool(data.get("archived"))

        tree = api_get(
            client,
            f"{API}/repos/{owner}/{name}/git/trees/{snap.default_branch}",
            params={"recursive": "1"},
        )
        tree.raise_for_status()
        entries = tree.json().get("tree", [])
        snap.paths = [
            e["path"] for e in entries if e.get("type") == "blob" and not _is_skippable(e["path"])
        ]

        wanted: list[str] = [p for p in KEY_FILES if p in snap.paths]

        sources = [
            p
            for p in snap.paths
            if p.endswith(SOURCE_SUFFIXES) and not _is_skippable(p)
        ]
        wanted.extend(sorted(sources)[:MAX_SOURCE_FILES])

        for path in wanted:
            snap.files[path] = _fetch_file(raw, owner, name, snap.default_branch, path)

        workflows = sorted(
            p
            for p in snap.paths
            if p.startswith(".github/workflows/") and p.endswith((".yml", ".yaml"))
        )
        for path in workflows[:MAX_WORKFLOW_FILES]:
            snap.workflows[path] = _fetch_file(raw, owner, name, snap.default_branch, path)

        # Top-level Markdown, for the superseded-citation rule. Archived copies
        # (for example versions/) are deliberately not read.
        doc_paths = sorted(
            p
            for p in snap.paths
            if "/" not in p and p.lower().endswith(".md") and p not in snap.files
        )
        for path in doc_paths[:MAX_DOC_FILES]:
            snap.docs[path] = _fetch_file(raw, owner, name, snap.default_branch, path)

    return snap


def _fetch_file(
    raw: httpx.Client, owner: str, name: str, ref: str, path: str, *, sleep=time.sleep
) -> str:
    """Read a file the tree lists. Raises FetchError if it cannot be read."""
    url = f"{RAW}/{owner}/{name}/{quote(ref, safe='')}/{quote(path)}"
    last = ""
    for attempt in range(RAW_ATTEMPTS):
        try:
            r = raw.get(url)
            if r.status_code == 200:
                return r.content.decode("utf-8", errors="replace")
            last = f"HTTP {r.status_code}"
        except httpx.HTTPError as exc:
            last = type(exc).__name__
        if attempt + 1 < RAW_ATTEMPTS:
            sleep(1.5 * (attempt + 1))
    raise FetchError(f"could not read {path}: {last}")


def parse_repo_arg(value: str) -> tuple[str, str]:
    """Accept 'owner/name' or a full GitHub URL."""
    cleaned = value.strip().rstrip("/")
    if cleaned.startswith("http"):
        parts = [p for p in cleaned.split("/") if p]
        cleaned = "/".join(parts[-2:])
    cleaned = cleaned.removesuffix(".git")
    if "/" not in cleaned:
        raise ValueError(f"Expected owner/name, got: {value}")
    owner, _, name = cleaned.partition("/")
    if not owner or not name:
        raise ValueError(f"Expected owner/name, got: {value}")
    return owner, name