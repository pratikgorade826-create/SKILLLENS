import base64
import re
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

import httpx

from app.core.config import get_settings
from app.schemas.models import GithubRepoSummary


class GitHubServiceError(RuntimeError):
    """Raised when public GitHub data cannot be retrieved."""


def parse_github_url(url: str) -> Tuple[str, Optional[str]]:
    """Extract (username, optional_repo_name) from a GitHub URL or username string."""
    raw = url.strip()
    if not raw:
        raise GitHubServiceError("GitHub URL cannot be empty.")

    if not raw.startswith(("http://", "https://")):
        if "/" in raw:
            raw = f"https://github.com/{raw.lstrip('/')}"
        else:
            return raw, None

    parsed = urlparse(raw)
    if "github.com" not in (parsed.netloc or "").lower():
        raise GitHubServiceError("Please provide a valid github.com profile or repository URL.")

    parts = [p for p in parsed.path.split("/") if p]
    if not parts:
        raise GitHubServiceError("No GitHub username found in URL.")

    username = parts[0]
    repo = parts[1].removesuffix(".git") if len(parts) >= 2 else None
    if not re.match(r"^[A-Za-z0-9-]+$", username):
        raise GitHubServiceError(f"Invalid GitHub username '{username}'.")
    return username, repo


def _github_headers() -> Dict[str, str]:
    settings = get_settings()
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "SkillLens-AI-MVP",
    }
    if settings.GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {settings.GITHUB_TOKEN}"
    return headers


async def _fetch_readme(client: httpx.AsyncClient, full_name: str) -> Tuple[bool, str]:
    try:
        resp = await client.get(f"https://api.github.com/repos/{full_name}/readme")
        if resp.status_code != 200:
            return False, ""
        payload = resp.json()
        encoded = payload.get("content", "")
        if not encoded:
            return False, ""
        decoded = base64.b64decode(encoded).decode("utf-8", errors="ignore")
        cleaned = re.sub(r"\s+", " ", decoded).strip()
        return True, cleaned[:1200]
    except Exception:
        return False, ""


async def _fetch_languages(client: httpx.AsyncClient, full_name: str) -> List[str]:
    try:
        resp = await client.get(f"https://api.github.com/repos/{full_name}/languages")
        if resp.status_code != 200:
            return []
        data = resp.json()
        if isinstance(data, dict):
            return list(data.keys())[:8]
    except Exception:
        pass
    return []


async def fetch_public_github_profile(
    github_url: str, max_repos: int = 6
) -> Dict[str, Any]:
    """Fetch public GitHub user info and top public non-fork repositories."""
    username, repo_name = parse_github_url(github_url)
    headers = _github_headers()

    async with httpx.AsyncClient(headers=headers, timeout=12.0) as client:
        if repo_name:
            # Specific repo inspection
            repo_resp = await client.get(f"https://api.github.com/repos/{username}/{repo_name}")
            if repo_resp.status_code == 404:
                raise GitHubServiceError(
                    f"Public repository '{username}/{repo_name}' was not found or is private."
                )
            if repo_resp.status_code in (403, 429):
                raise GitHubServiceError(
                    "GitHub API rate limit exceeded. Configure GITHUB_TOKEN or use demo mode."
                )
            if repo_resp.status_code != 200:
                raise GitHubServiceError(f"GitHub API error ({repo_resp.status_code}).")
            repos_raw = [repo_resp.json()]
            user_data = {"login": username, "html_url": f"https://github.com/{username}", "public_repos": 1, "followers": 0}
        else:
            user_resp = await client.get(f"https://api.github.com/users/{username}")
            if user_resp.status_code == 404:
                raise GitHubServiceError(f"GitHub user '{username}' was not found.")
            if user_resp.status_code in (403, 429):
                raise GitHubServiceError(
                    "GitHub API rate limit exceeded. Configure GITHUB_TOKEN or use demo mode."
                )
            if user_resp.status_code != 200:
                raise GitHubServiceError(f"GitHub API error ({user_resp.status_code}).")
            user_data = user_resp.json()

            repos_resp = await client.get(
                f"https://api.github.com/users/{username}/repos",
                params={"sort": "updated", "per_page": 20, "type": "owner"},
            )
            if repos_resp.status_code != 200:
                raise GitHubServiceError(
                    f"Failed to list public repositories ({repos_resp.status_code})."
                )
            repos_raw = [r for r in repos_resp.json() if not r.get("fork")]

        repos_sorted = sorted(
            repos_raw,
            key=lambda r: (r.get("stargazers_count", 0), r.get("updated_at") or ""),
            reverse=True,
        )[:max_repos]

        summaries: List[GithubRepoSummary] = []
        for repo in repos_sorted:
            full_name = repo["full_name"]
            has_readme, excerpt = await _fetch_readme(client, full_name)
            langs = await _fetch_languages(client, full_name)
            if not langs and repo.get("language"):
                langs = [repo["language"]]
            summaries.append(
                GithubRepoSummary(
                    name=repo["name"],
                    full_name=full_name,
                    html_url=repo.get("html_url", f"https://github.com/{full_name}"),
                    description=repo.get("description"),
                    language=repo.get("language"),
                    languages_used=langs,
                    stars=repo.get("stargazers_count", 0),
                    forks=repo.get("forks_count", 0),
                    topics=repo.get("topics") or [],
                    has_readme=has_readme,
                    readme_excerpt=excerpt,
                    updated_at=repo.get("updated_at"),
                )
            )

    return {
        "username": user_data.get("login", username),
        "profile_url": user_data.get("html_url", f"https://github.com/{username}"),
        "public_repos_count": user_data.get("public_repos", len(summaries)),
        "followers": user_data.get("followers", 0),
        "repos": summaries,
    }


async def fetch_repo_for_evaluation(repo_url: str) -> Dict[str, Any]:
    """Fetch public repository metadata, README, languages, and root file structure."""
    owner, repo_name = parse_github_url(repo_url)
    if not repo_name:
        raise GitHubServiceError(
            "Please provide a full GitHub repository URL (e.g. https://github.com/user/repo)."
        )

    headers = _github_headers()
    full_name = f"{owner}/{repo_name}"

    async with httpx.AsyncClient(headers=headers, timeout=12.0) as client:
        repo_resp = await client.get(f"https://api.github.com/repos/{full_name}")
        if repo_resp.status_code == 404:
            raise GitHubServiceError(
                f"Public repository '{full_name}' was not found or is private."
            )
        if repo_resp.status_code in (403, 429):
            raise GitHubServiceError(
                "GitHub API rate limit exceeded. Configure GITHUB_TOKEN or evaluate a sample repository."
            )
        if repo_resp.status_code != 200:
            raise GitHubServiceError(f"GitHub API error ({repo_resp.status_code}).")

        repo_meta = repo_resp.json()
        has_readme, readme_excerpt = await _fetch_readme(client, full_name)
        languages = await _fetch_languages(client, full_name)

        contents_resp = await client.get(f"https://api.github.com/repos/{full_name}/contents")
        root_entries: List[str] = []
        if contents_resp.status_code == 200 and isinstance(contents_resp.json(), list):
            for entry in contents_resp.json()[:40]:
                prefix = "[DIR]" if entry.get("type") == "dir" else "[FILE]"
                root_entries.append(f"{prefix} {entry.get('name', '')}")

        # Fetch up to 2 key code/config files for deeper static inspection
        inspected_files: List[Dict[str, str]] = []
        if contents_resp.status_code == 200 and isinstance(contents_resp.json(), list):
            candidates = [
                e for e in contents_resp.json()
                if e.get("type") == "file"
                and e.get("size", 0) < 30000
                and any(
                    (e.get("name") or "").lower().endswith(ext)
                    for ext in (".py", ".sql", ".ts", ".tsx", ".js", ".md", "requirements.txt", "package.json")
                )
                and (e.get("name") or "").lower() != "readme.md"
            ][:2]
            for cand in candidates:
                dl_url = cand.get("download_url")
                if dl_url:
                    try:
                        f_resp = await client.get(dl_url)
                        if f_resp.status_code == 200:
                            inspected_files.append(
                                {
                                    "name": cand["name"],
                                    "snippet": f_resp.text[:1200],
                                }
                            )
                    except Exception:
                        pass

    return {
        "full_name": full_name,
        "name": repo_meta.get("name", repo_name),
        "html_url": repo_meta.get("html_url", repo_url),
        "description": repo_meta.get("description") or "",
        "languages": languages,
        "topics": repo_meta.get("topics") or [],
        "stars": repo_meta.get("stargazers_count", 0),
        "has_readme": has_readme,
        "readme_excerpt": readme_excerpt,
        "root_entries": root_entries,
        "inspected_files": inspected_files,
        "default_branch": repo_meta.get("default_branch", "main"),
    }
