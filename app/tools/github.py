"""GitHub repository analysis.

Fetches only public metadata plus a recursive file listing. Works
unauthenticated (60 requests/hour) or with a token (5,000/hour). Every failure
mode is translated into a domain error with an actionable hint.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import quote, urlparse

import httpx
from pydantic import BaseModel, Field

from app.config import Settings
from app.exceptions import ExternalServiceError, RateLimitError, ValidationFailure
from app.logging import get_logger
from app.models.project import LanguageShare, RepoMetrics, RepoSnapshot
from app.tools.base import BaseTool, ToolContext

logger = get_logger(__name__)

_SOURCE_EXTENSIONS = {
    ".py",
    ".pyi",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".java",
    ".kt",
    ".go",
    ".rs",
    ".c",
    ".h",
    ".cpp",
    ".hpp",
    ".cc",
    ".cs",
    ".rb",
    ".php",
    ".scala",
    ".swift",
    ".sql",
    ".sh",
    ".vue",
    ".svelte",
    ".m",
    ".ex",
    ".exs",
    ".clj",
    ".dart",
}
_DOC_EXTENSIONS = {".md", ".rst", ".adoc", ".mdx"}
_CI_FILES = {".gitlab-ci.yml", "Jenkinsfile", ".travis.yml", "azure-pipelines.yml", "bitbucket-pipelines.yml"}
_DOCKER_FILES = {"dockerfile", "docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"}
_OWNER_REPO = re.compile(r"^[A-Za-z0-9_.-]+$")


class GitHubInput(BaseModel):
    repository: str = Field(description="GitHub URL or 'owner/repo'.")
    activity_days: int = Field(default=90, ge=7, le=365)


class GitHubRepoAnalyzerTool(BaseTool):
    name = "github_repo"
    description = (
        "Collect repository metadata, languages, contributors, recent commit "
        "activity and a file tree, then derive portfolio metrics."
    )
    tags = frozenset({"github", "portfolio", "external"})
    input_model = GitHubInput

    def __init__(self, settings: Settings, *, client: httpx.AsyncClient | None = None) -> None:
        self._settings = settings
        self._owns_client = client is None
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "CareerTwin-AI/1.0",
        }
        if settings.github_token:
            headers["Authorization"] = f"Bearer {settings.github_token}"
        self._client = client or httpx.AsyncClient(
            base_url=settings.github_api_url.rstrip("/"),
            timeout=httpx.Timeout(settings.github_timeout_seconds, connect=5.0),
            headers=headers,
            follow_redirects=True,
        )

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    def build_input(self, context: ToolContext) -> GitHubInput:
        return GitHubInput(repository=str(context.require("repository")))

    async def run(self, payload: GitHubInput) -> RepoSnapshot:
        owner, repo = parse_repository(payload.repository)
        base = f"/repos/{owner}/{repo}"
        notes: list[str] = []

        data = await self._get_json(base)
        languages = await self._get_json(f"{base}/languages", default={})
        contributors = await self._get_json(f"{base}/contributors", params={"per_page": 100}, default=[])
        since = (datetime.now(UTC) - timedelta(days=payload.activity_days)).strftime("%Y-%m-%dT%H:%M:%SZ")
        commits = await self._get_json(f"{base}/commits", params={"since": since, "per_page": 100}, default=[])

        branch = data.get("default_branch") or "main"
        tree = await self._get_json(f"{base}/git/trees/{quote(branch, safe='')}", params={"recursive": "1"}, default={})
        readme = await self._get_readme(owner, repo)

        if tree.get("truncated"):
            notes.append("File tree was truncated by GitHub; file counts are a lower bound.")
        if isinstance(contributors, list) and len(contributors) >= 100:
            notes.append("Contributor count capped at 100.")
        if isinstance(commits, list) and len(commits) >= 100:
            notes.append("Recent commit count capped at 100.")

        paths = [
            str(item.get("path", ""))
            for item in tree.get("tree", [])
            if item.get("type") == "blob" and item.get("path")
        ]
        metrics = compute_metrics(
            paths=paths,
            readme=readme,
            commits_recent=len(commits) if isinstance(commits, list) else 0,
            contributor_count=len(contributors) if isinstance(contributors, list) else 0,
            repo=data,
        )

        language_shares = _language_shares(languages)
        license_info = data.get("license") or {}

        return RepoSnapshot(
            url=data.get("html_url") or f"https://github.com/{owner}/{repo}",
            owner=owner,
            name=repo,
            full_name=data.get("full_name") or f"{owner}/{repo}",
            description=data.get("description"),
            default_branch=branch,
            primary_language=data.get("language"),
            languages=language_shares,
            topics=list(data.get("topics") or []),
            license=(license_info.get("spdx_id") or license_info.get("name")) if license_info else None,
            created_at=_parse_dt(data.get("created_at")),
            pushed_at=_parse_dt(data.get("pushed_at")),
            archived=bool(data.get("archived")),
            homepage=data.get("homepage") or None,
            notes=notes,
            metrics=metrics,
        )

    # -- HTTP ---------------------------------------------------------------
    async def _get_json(
        self,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        default: Any = None,
    ) -> Any:
        response = await self._request(path, params=params)
        if response is None:
            return default
        try:
            return response.json()
        except ValueError as exc:
            raise ExternalServiceError("GitHub returned malformed JSON.", details={"path": path}) from exc

    async def _get_readme(self, owner: str, repo: str) -> str:
        response = await self._request(
            f"/repos/{owner}/{repo}/readme",
            accept="application/vnd.github.raw",
        )
        if response is None:
            return ""
        return response.text[:120_000]

    async def _request(
        self,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        accept: str | None = None,
    ) -> httpx.Response | None:
        try:
            response = await self._client.get(path, params=params, headers={"Accept": accept} if accept else None)
        except httpx.HTTPError as exc:
            raise ExternalServiceError(
                "Could not reach the GitHub API.", details={"path": path, "reason": str(exc)}
            ) from exc

        if response.status_code == 404:
            if path.endswith("/readme"):
                return None
            if path.endswith("/languages") or path.endswith("/contributors"):
                return None
            raise ExternalServiceError(
                "Repository not found, or it is private.",
                code="repository_not_found",
                status_code=404,
                details={
                    "path": path,
                    "hint": "Use a public repository URL, or configure CARREERTWIN_GITHUB_TOKEN.",
                },
            )

        remaining = response.headers.get("x-ratelimit-remaining")
        if response.status_code in {403, 429} and remaining in {"0", 0}:
            reset = response.headers.get("x-ratelimit-reset")
            raise RateLimitError(
                "GitHub API rate limit exceeded.",
                details={
                    "reset": _parse_epoch(reset),
                    "hint": "Set CARREERTWIN_GITHUB_TOKEN to raise the limit from 60 to 5,000/hour.",
                },
            )

        if response.status_code >= 400:
            raise ExternalServiceError(
                f"GitHub API returned HTTP {response.status_code}.",
                details={"path": path, "body": response.text[:400]},
            )
        return response


def parse_repository(spec: str) -> tuple[str, str]:
    """Accept ``owner/repo``, full URLs, and URLs with ``/tree/branch`` suffixes."""
    value = (spec or "").strip()
    if not value:
        raise ValidationFailure("A repository URL or 'owner/repo' is required.")

    if value.startswith(("http://", "https://")):
        parsed = urlparse(value)
        if not parsed.netloc.lower().endswith("github.com"):
            raise ValidationFailure(
                "Only github.com repositories are supported.",
                details={"received": parsed.netloc},
            )
        parts = [part for part in parsed.path.split("/") if part]
        if len(parts) < 2:
            raise ValidationFailure("The GitHub URL must include an owner and repository.")
        owner, repo = parts[0], parts[1]
    else:
        parts = value.rstrip("/").split("/")
        if len(parts) != 2:
            raise ValidationFailure("Repository must be a GitHub URL or 'owner/repo'.", details={"received": spec})
        owner, repo = parts[0], parts[1]

    repo = repo.removesuffix(".git")
    if not _OWNER_REPO.match(owner) or not _OWNER_REPO.match(repo):
        raise ValidationFailure("The repository owner or name contains invalid characters.")
    return owner, repo


def compute_metrics(
    *,
    paths: list[str],
    readme: str,
    commits_recent: int,
    contributor_count: int,
    repo: dict[str, Any],
) -> RepoMetrics:
    source_files = 0
    test_files = 0
    doc_files = 0

    for path in paths:
        lowered = path.lower()
        filename = lowered.rsplit("/", 1)[-1]
        suffix = "." + filename.rsplit(".", 1)[-1] if "." in filename else ""
        segments = set(lowered.split("/")[:-1])

        if suffix in _SOURCE_EXTENSIONS:
            source_files += 1
            if "test" in filename or "spec" in filename or segments & {"test", "tests", "spec", "specs", "__tests__"}:
                test_files += 1
        if suffix in _DOC_EXTENSIONS or lowered.startswith("docs/"):
            doc_files += 1

    normalized = {path.lower().lstrip("./") for path in paths}
    has_ci = any(
        path.startswith(".github/workflows/") or path in _CI_FILES or path.startswith(".circleci/")
        for path in normalized
    )
    has_docker = any(path.rsplit("/", 1)[-1] in _DOCKER_FILES for path in normalized)
    has_license = "license" in normalized or "license.md" in normalized or bool(repo.get("license"))
    has_readme = bool(readme.strip())
    has_typed = (
        "tsconfig.json" in normalized
        or "py.typed" in normalized
        or "mypy.ini" in normalized
        or any(path.endswith((".ts", ".tsx")) for path in normalized)
    )

    return RepoMetrics(
        stars=int(repo.get("stargazers_count") or 0),
        forks=int(repo.get("forks_count") or 0),
        open_issues=int(repo.get("open_issues_count") or 0),
        watchers=int(repo.get("subscribers_count") or repo.get("watchers_count") or 0),
        size_kb=int(repo.get("size") or 0),
        commit_count_recent=commits_recent,
        contributor_count=contributor_count,
        file_count=len(paths),
        source_file_count=source_files,
        test_file_count=test_files,
        doc_file_count=doc_files,
        readme_words=len(readme.split()),
        test_to_source_ratio=round(test_files / max(1, source_files), 3),
        has_tests=test_files > 0,
        has_ci=has_ci,
        has_docker=has_docker,
        has_readme=has_readme,
        has_license=has_license,
        has_typed_code=has_typed,
    )


def _language_shares(languages: Any) -> list[LanguageShare]:
    if not isinstance(languages, dict) or not languages:
        return []
    total = sum(int(value or 0) for value in languages.values()) or 1
    shares = [
        LanguageShare(
            language=str(name),
            percentage=round(int(bytes_count or 0) / total * 100, 1),
        )
        for name, bytes_count in languages.items()
    ]
    return sorted(shares, key=lambda item: item.percentage, reverse=True)


def _parse_dt(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _parse_epoch(value: str | None) -> str | None:
    if not value or not value.isdigit():
        return None
    return datetime.fromtimestamp(int(value), tz=UTC).isoformat()


__all__ = [
    "GitHubInput",
    "GitHubRepoAnalyzerTool",
    "compute_metrics",
    "parse_repository",
]
