"""Deep public GitHub profile and repository analyzer built cleanly over github_service helpers."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

import httpx

from app.schemas.models import GithubRepoDetailed
from app.services.github_service import (
    GitHubServiceError,
    _fetch_languages,
    _fetch_readme,
    _github_headers,
    parse_github_url,
)
from app.utils.skills_normalizer import normalize_skill_name

FRAMEWORK_SIGNATURES: Dict[str, Tuple[str, ...]] = {
    "React": ("react", "react-dom"),
    "Next.js": ("next",),
    "Vite": ("vite",),
    "Tailwind CSS": ("tailwindcss",),
    "Express": ("express",),
    "FastAPI": ("fastapi",),
    "Django": ("django",),
    "Flask": ("flask",),
    "PyTorch": ("torch", "pytorch"),
    "TensorFlow": ("tensorflow",),
    "Scikit-learn": ("scikit-learn", "sklearn"),
    "Pandas": ("pandas",),
    "NumPy": ("numpy",),
    "LangChain": ("langchain",),
    "Google Gemini SDK": ("google-genai", "google-generativeai"),
    "Docker": ("dockerfile", "docker-compose"),
    "PostgreSQL": ("psycopg", "pg", "postgres"),
    "MongoDB": ("pymongo", "motor", "mongoose", "mongodb"),
    "SQLite": ("sqlite3", "aiosqlite"),
    "TypeScript": ("typescript",),
}


async def _fetch_pinned_repos(username: str) -> List[str]:
    """Best-effort fetch of public pinned repository names from GitHub profile HTML."""
    try:
        async with httpx.AsyncClient(
            headers={"User-Agent": "SkillLens-AI-MVP"},
            timeout=6.0,
            follow_redirects=True,
        ) as client:
            resp = await client.get(f"https://github.com/{username}")
            if resp.status_code != 200:
                return []
            matches = re.findall(
                rf'href="/{re.escape(username)}/([A-Za-z0-9._-]+)"[^>]*class="[^"]*text-bold',
                resp.text,
            )
            if not matches:
                # Alternate GitHub pinned markup fallback
                matches = re.findall(
                    rf'<span class="repo"[^>]*>([^<]+)</span>',
                    resp.text,
                )
            return list(dict.fromkeys(m.strip() for m in matches if m.strip()))[:6]
    except Exception:
        return []


async def _fetch_contributors_count(client: httpx.AsyncClient, full_name: str) -> Optional[int]:
    try:
        resp = await client.get(
            f"https://api.github.com/repos/{full_name}/contributors",
            params={"per_page": 20, "anon": "false"},
        )
        if resp.status_code == 200 and isinstance(resp.json(), list):
            return len(resp.json())
    except Exception:
        pass
    return None


async def _fetch_recent_commits_count(client: httpx.AsyncClient, full_name: str) -> Optional[int]:
    try:
        resp = await client.get(
            f"https://api.github.com/repos/{full_name}/commits",
            params={"per_page": 20},
        )
        if resp.status_code == 200 and isinstance(resp.json(), list):
            return len(resp.json())
        if resp.status_code == 409:
            return 0  # Git Repository is empty
    except Exception:
        pass
    return None


async def _detect_frameworks_in_repo(
    client: httpx.AsyncClient,
    full_name: str,
    readme_excerpt: str,
    topics: List[str],
) -> Tuple[List[str], bool]:
    """Detect frameworks from root manifest files, topics, and README; also check if repo is empty."""
    detected: List[str] = []
    combined_blobs: List[str] = [readme_excerpt.lower(), " ".join(topics).lower()]
    is_empty = False

    try:
        contents_resp = await client.get(f"https://api.github.com/repos/{full_name}/contents")
        if contents_resp.status_code == 404:
            # Verify whether empty vs missing
            return [], True
        if contents_resp.status_code == 200 and isinstance(contents_resp.json(), list):
            entries = contents_resp.json()
            if len(entries) == 0:
                return [], True
            names_lower = [(e.get("name") or "").lower() for e in entries]
            combined_blobs.append(" ".join(names_lower))
            manifest_names = {"package.json", "requirements.txt", "pyproject.toml", "dockerfile"}
            for entry in entries:
                fname = (entry.get("name") or "").lower()
                if fname in manifest_names and entry.get("size", 0) < 40000 and entry.get("download_url"):
                    try:
                        dl = await client.get(entry["download_url"])
                        if dl.status_code == 200:
                            combined_blobs.append(dl.text[:6000].lower())
                    except Exception:
                        pass
    except Exception:
        pass

    haystack = "\n".join(combined_blobs)
    for fw, needles in FRAMEWORK_SIGNATURES.items():
        if any(n in haystack for n in needles):
            detected.append(normalize_skill_name(fw) or fw)

    return list(dict.fromkeys(detected)), is_empty


def _classify_repo_activity(
    is_empty: bool,
    pushed_at: Optional[str],
    commits_count: Optional[int],
    has_readme: bool,
    stars: int,
) -> str:
    if is_empty or commits_count == 0:
        return "Empty/Inaccessible"
    days_since_push: Optional[int] = None
    if pushed_at:
        try:
            dt = datetime.fromisoformat(pushed_at.replace("Z", "+00:00"))
            days_since_push = (datetime.now(timezone.utc) - dt).days
        except Exception:
            days_since_push = None
    if days_since_push is not None and days_since_push <= 90:
        return "Active"
    if has_readme or (commits_count or 0) >= 4 or stars > 0:
        return "Completed"
    return "Inactive"


async def _fetch_raw_readme_and_frameworks(
    client: httpx.AsyncClient,
    full_name: str,
    default_branch: str,
    topics: List[str],
) -> Tuple[bool, str, List[str]]:
    """Fetch README and manifest files directly from raw.githubusercontent.com without consuming REST API quota."""
    branches = list(dict.fromkeys([default_branch or "main", "main", "master"]))
    has_readme = False
    readme_excerpt = ""
    blobs: List[str] = [" ".join(topics).lower()]

    for br in branches:
        for fname in ("README.md", "readme.md", "Readme.md"):
            try:
                r = await client.get(f"https://raw.githubusercontent.com/{full_name}/{br}/{fname}")
                if r.status_code == 200 and r.text.strip():
                    cleaned = re.sub(r"\s+", " ", r.text).strip()
                    has_readme = True
                    readme_excerpt = cleaned[:1200]
                    blobs.append(cleaned[:4000].lower())
                    break
            except Exception:
                pass
        if has_readme:
            break

    for fname in ("package.json", "requirements.txt", "pyproject.toml", "Dockerfile"):
        for br in branches[:2]:
            try:
                r = await client.get(f"https://raw.githubusercontent.com/{full_name}/{br}/{fname}")
                if r.status_code == 200 and r.text.strip():
                    blobs.append(fname.lower())
                    blobs.append(r.text[:6000].lower())
                    break
            except Exception:
                pass

    haystack = "\n".join(blobs)
    detected: List[str] = []
    for fw, needles in FRAMEWORK_SIGNATURES.items():
        if any(n in haystack for n in needles):
            detected.append(normalize_skill_name(fw) or fw)

    return has_readme, readme_excerpt, list(dict.fromkeys(detected))


async def _fetch_github_public_web_fallback(
    username: str,
    specific_repo: Optional[str],
    pinned_names: List[str],
    max_repos: int = 5,
) -> Dict[str, Any]:
    """Fallback using public GitHub web pages + raw.githubusercontent.com when api.github.com is rate-limited (403/429)."""
    headers = {"User-Agent": "Mozilla/5.0 (compatible; SkillLens-AI/1.0)"}
    limitations: List[str] = [
        "Only publicly visible GitHub profile and repository data can be analyzed; private repositories are not accessible without explicit OAuth authorization.",
        "GitHub unauthenticated REST API rate limit was temporarily reached; public repository data, READMEs, and manifests were fetched directly from public GitHub pages (exact commit counts and contributor lists unavailable without GITHUB_TOKEN).",
    ]

    async with httpx.AsyncClient(headers=headers, timeout=15.0, follow_redirects=True) as client:
        profile_resp = await client.get(f"https://github.com/{username}")
        if profile_resp.status_code == 404:
            raise GitHubServiceError(f"GitHub profile '{username}' was not found.")
        if profile_resp.status_code != 200:
            raise GitHubServiceError(
                f"Unable to load GitHub profile '{username}' (HTTP {profile_resp.status_code})."
            )

        html = profile_resp.text
        title_m = re.search(r'<span class="p-name[^"]*"[^>]*>(.*?)</span>', html, re.S)
        display_name = re.sub(r"<[^>]+>", "", title_m.group(1)).strip() if title_m else ""
        bio_m = re.search(r'<div class="p-note[^"]*"[^>]*>(.*?)</div>', html, re.S)
        bio = re.sub(r"<[^>]+>", "", bio_m.group(1)).strip() if bio_m else ""

        repo_names: List[str] = []
        tab_lang_map: Dict[str, str] = {}
        if specific_repo:
            repo_names = [specific_repo]
        else:
            tabs_resp = await client.get(f"https://github.com/{username}?tab=repositories")
            tab_html = tabs_resp.text if tabs_resp.status_code == 200 else html
            found = re.findall(
                rf'href="/{re.escape(username)}/([A-Za-z0-9._-]+)"[^>]*itemprop="name codeRepository"',
                tab_html,
            )
            if not found:
                found = re.findall(
                    rf'itemprop="name codeRepository"[^>]*>\s*([A-Za-z0-9._-]+)',
                    tab_html,
                )
            for blk in tab_html.split("<li ")[1:]:
                nm_m = re.search(rf'href="/{re.escape(username)}/([A-Za-z0-9._-]+)"[^>]*itemprop="name codeRepository"', blk)
                lg_m = re.search(r'itemprop="programmingLanguage"[^>]*>\s*([^<]+?)\s*<', blk)
                if nm_m and lg_m:
                    tab_lang_map[nm_m.group(1)] = lg_m.group(1).strip()
            repo_names = list(dict.fromkeys([*pinned_names, *found]))[:max_repos]

        if not repo_names:
            limitations.append(
                f"GitHub account '@{username}' has no publicly listed repositories available for inspection."
            )

        pinned_lower = {p.lower() for p in pinned_names}
        detailed_repos: List[GithubRepoDetailed] = []
        language_counts: Dict[str, int] = {}
        empty_or_inaccessible: List[str] = []

        for rname in repo_names:
            full_name = f"{username}/{rname}"
            r_page = await client.get(f"https://github.com/{full_name}")
            if r_page.status_code == 404:
                empty_or_inaccessible.append(rname)
                continue
            r_html = r_page.text
            is_fork = 'forked from' in r_html.lower()
            if is_fork and not specific_repo:
                continue

            desc_m = re.search(r'<p class="f4 my-3"[^>]*>(.*?)</p>', r_html, re.S)
            description = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", desc_m.group(1))).strip() if desc_m else None

            lang_matches = re.findall(
                r'class="color-fg-default text-bold[^"]*"[^>]*>\s*([^<\n]+)\s*</span>',
                r_html,
            )
            if not lang_matches and rname in tab_lang_map:
                lang_matches = [tab_lang_map[rname]]
            langs = list(dict.fromkeys(normalize_skill_name(lg.strip()) or lg.strip() for lg in lang_matches[:6] if lg.strip()))
            primary_lang = langs[0] if langs else None
            for lg in langs:
                language_counts[lg] = language_counts.get(lg, 0) + 1

            topics = re.findall(r'data-octo-click="topic_click"[^>]*>\s*([^<\n]+)\s*</a>', r_html)
            topics = [t.strip() for t in topics if t.strip()][:8]

            has_readme, excerpt, frameworks = await _fetch_raw_readme_and_frameworks(
                client, full_name, "main", topics
            )

            truly_empty = (not has_readme and not langs and not frameworks and "is empty" in r_html.lower())
            note: Optional[str] = None
            status = "Active" if has_readme or langs else "Inactive"
            if truly_empty:
                empty_or_inaccessible.append(rname)
                status = "Empty/Inaccessible"
                note = "Repository appears empty or has no inspectable default branch files."
            elif not has_readme:
                note = "No README found; analysis relies on repository metadata, languages, and manifests."

            detailed_repos.append(
                GithubRepoDetailed(
                    name=rname,
                    full_name=full_name,
                    html_url=f"https://github.com/{full_name}",
                    description=description,
                    language=primary_lang,
                    languages_used=langs,
                    detected_frameworks=frameworks,
                    stars=0,
                    forks=0,
                    topics=topics,
                    has_readme=has_readme,
                    readme_excerpt=excerpt,
                    contributors_count=None,
                    recent_commits_count=None,
                    last_pushed_at=None,
                    is_pinned=(rname.lower() in pinned_lower),
                    is_empty=truly_empty,
                    activity_status=status,  # type: ignore[arg-type]
                    analysis_note=note,
                )
            )

    return {
        "username": username,
        "name": display_name,
        "bio": bio,
        "profile_url": f"https://github.com/{username}",
        "public_repos_count": len(detailed_repos),
        "followers": 0,
        "pinned_repos": pinned_names,
        "empty_or_inaccessible_repos": empty_or_inaccessible,
        "language_breakdown": [
            {"language": k, "repos": v}
            for k, v in sorted(language_counts.items(), key=lambda kv: kv[1], reverse=True)
        ],
        "repos": detailed_repos,
        "limitations": list(dict.fromkeys(limitations)),
    }


async def analyze_github_profile_deep(
    github_url: str, max_repos: int = 5
) -> Dict[str, Any]:
    """Validate URL, fetch public profile/repos/pinned/README/languages/commits/contributors."""
    username, specific_repo = parse_github_url(github_url)
    headers = _github_headers()

    limitations: List[str] = [
        "Only publicly visible GitHub profile and repository data can be analyzed; private repositories are not accessible without explicit OAuth authorization.",
    ]

    pinned_names = await _fetch_pinned_repos(username)

    async with httpx.AsyncClient(headers=headers, timeout=15.0) as client:
        if specific_repo:
            user_resp = await client.get(f"https://api.github.com/users/{username}")
            user_data = user_resp.json() if user_resp.status_code == 200 else {
                "login": username,
                "html_url": f"https://github.com/{username}",
                "public_repos": 1,
                "followers": 0,
            }
            repo_resp = await client.get(f"https://api.github.com/repos/{username}/{specific_repo}")
            if repo_resp.status_code == 404:
                raise GitHubServiceError(
                    f"Public repository '{username}/{specific_repo}' was not found or is private."
                )
            if repo_resp.status_code in (403, 429):
                return await _fetch_github_public_web_fallback(
                    username, specific_repo, pinned_names, max_repos=max_repos
                )
            if repo_resp.status_code != 200:
                raise GitHubServiceError(f"GitHub API error ({repo_resp.status_code}).")
            repos_raw = [repo_resp.json()]
        else:
            user_resp = await client.get(f"https://api.github.com/users/{username}")
            if user_resp.status_code == 404:
                raise GitHubServiceError(f"GitHub profile '{username}' was not found.")
            if user_resp.status_code in (403, 429):
                return await _fetch_github_public_web_fallback(
                    username, None, pinned_names, max_repos=max_repos
                )
            if user_resp.status_code != 200:
                raise GitHubServiceError(f"GitHub API error ({user_resp.status_code}).")
            user_data = user_resp.json()

            repos_resp = await client.get(
                f"https://api.github.com/users/{username}/repos",
                params={"sort": "pushed", "per_page": 30, "type": "owner"},
            )
            if repos_resp.status_code in (403, 429):
                return await _fetch_github_public_web_fallback(
                    username, None, pinned_names, max_repos=max_repos
                )
            if repos_resp.status_code != 200:
                raise GitHubServiceError(
                    f"Failed to retrieve public repositories ({repos_resp.status_code})."
                )
            all_repos = repos_resp.json() if isinstance(repos_resp.json(), list) else []
            fork_count = sum(1 for r in all_repos if r.get("fork"))
            if fork_count:
                limitations.append(
                    f"Excluded {fork_count} forked repository(ies) from original-work attribution unless directly owned."
                )
            repos_raw = [r for r in all_repos if not r.get("fork")]

        if not repos_raw:
            limitations.append(
                f"GitHub account '@{username}' has no non-fork public repositories available for code inspection."
            )

        pinned_lower = {p.lower() for p in pinned_names}
        repos_sorted = sorted(
            repos_raw,
            key=lambda r: (
                1 if (r.get("name") or "").lower() in pinned_lower else 0,
                r.get("stargazers_count", 0),
                r.get("pushed_at") or "",
            ),
            reverse=True,
        )[:max_repos]

        detailed_repos: List[GithubRepoDetailed] = []
        language_counts: Dict[str, int] = {}
        empty_or_inaccessible: List[str] = []

        for idx, repo in enumerate(repos_sorted):
            full_name = repo["full_name"]
            is_empty = int(repo.get("size") or 0) == 0
            topics = repo.get("topics") or []
            default_br = repo.get("default_branch") or "main"

            if is_empty:
                empty_or_inaccessible.append(repo["name"])
                detailed_repos.append(
                    GithubRepoDetailed(
                        name=repo["name"],
                        full_name=full_name,
                        html_url=repo.get("html_url", f"https://github.com/{full_name}"),
                        description=repo.get("description"),
                        language=repo.get("language"),
                        languages_used=[repo["language"]] if repo.get("language") else [],
                        detected_frameworks=[],
                        stars=repo.get("stargazers_count", 0),
                        forks=repo.get("forks_count", 0),
                        topics=topics,
                        has_readme=False,
                        readme_excerpt="",
                        contributors_count=0,
                        recent_commits_count=0,
                        last_pushed_at=repo.get("pushed_at"),
                        is_pinned=(repo["name"].lower() in pinned_lower),
                        is_empty=True,
                        activity_status="Empty/Inaccessible",
                        analysis_note="Repository is empty (0 KB) or contains no commits.",
                    )
                )
                continue

            # Fetch README & manifests from raw.githubusercontent.com (0 REST API quota cost!)
            has_readme, excerpt, frameworks = await _fetch_raw_readme_and_frameworks(
                client, full_name, default_br, topics
            )
            langs = await _fetch_languages(client, full_name)
            if not langs and repo.get("language"):
                langs = [repo["language"]]
            for lg in langs:
                canon_lg = normalize_skill_name(lg) or lg
                language_counts[canon_lg] = language_counts.get(canon_lg, 0) + 1

            # Limit commit/contributor REST calls to top 3 repos to avoid exhausting unauthenticated quota
            contributors = await _fetch_contributors_count(client, full_name) if idx < 3 else None
            commits_cnt = await _fetch_recent_commits_count(client, full_name) if idx < 3 else None

            truly_empty = commits_cnt == 0
            status = _classify_repo_activity(
                is_empty=truly_empty,
                pushed_at=repo.get("pushed_at"),
                commits_count=commits_cnt,
                has_readme=has_readme,
                stars=repo.get("stargazers_count", 0),
            )
            note: Optional[str] = None
            if truly_empty:
                empty_or_inaccessible.append(repo["name"])
                note = "Repository is empty or contains no inspectable commits."
            elif not has_readme:
                note = "No README found; analysis relies on metadata, languages, and manifests."

            detailed_repos.append(
                GithubRepoDetailed(
                    name=repo["name"],
                    full_name=full_name,
                    html_url=repo.get("html_url", f"https://github.com/{full_name}"),
                    description=repo.get("description"),
                    language=repo.get("language"),
                    languages_used=langs,
                    detected_frameworks=frameworks,
                    stars=repo.get("stargazers_count", 0),
                    forks=repo.get("forks_count", 0),
                    topics=topics,
                    has_readme=has_readme,
                    readme_excerpt=excerpt,
                    contributors_count=contributors,
                    recent_commits_count=commits_cnt,
                    last_pushed_at=repo.get("pushed_at"),
                    is_pinned=(repo["name"].lower() in pinned_lower),
                    is_empty=truly_empty,
                    activity_status=status,  # type: ignore[arg-type]
                    analysis_note=note,
                )
            )

        if empty_or_inaccessible:
            limitations.append(
                f"Empty or minimal repositories could not be deeply analyzed: {', '.join(empty_or_inaccessible)}."
            )

    return {
        "username": user_data.get("login", username),
        "name": user_data.get("name") or "",
        "bio": user_data.get("bio") or "",
        "profile_url": user_data.get("html_url", f"https://github.com/{username}"),
        "public_repos_count": user_data.get("public_repos", len(detailed_repos)),
        "followers": user_data.get("followers", 0),
        "pinned_repos": pinned_names,
        "empty_or_inaccessible_repos": empty_or_inaccessible,
        "language_breakdown": [
            {"language": k, "repos": v}
            for k, v in sorted(language_counts.items(), key=lambda kv: kv[1], reverse=True)
        ],
        "repos": detailed_repos,
        "limitations": list(dict.fromkeys(limitations)),
    }
