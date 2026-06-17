from __future__ import annotations

import base64
from typing import Optional

from config import ScreenerConfig

from ..clients.github_client import GitHubAPIError, GitHubClient
from ..core.models import CandidateRepo, DeveloperProfile
from ..core.utils import clean_text, extract_external_links
from .innovation import InnovationJudge
from .rules import ExclusionRuleEngine
from .summarizer import ReadmeSummarizer


class CandidateEnricher:
    """Fetches detailed metadata for a candidate repository."""

    def __init__(
        self,
        client: GitHubClient,
        config: ScreenerConfig,
        summarizer: ReadmeSummarizer,
        exclusion_rules: ExclusionRuleEngine,
        innovation_judge: InnovationJudge,
    ) -> None:
        self.client = client
        self.config = config
        self.summarizer = summarizer
        self.exclusion_rules = exclusion_rules
        self.innovation_judge = innovation_judge

    def enrich(
        self,
        repo: dict,
        candidate_type: str,
        stars_added_3m: Optional[int],
        star_count_partial: bool,
    ) -> CandidateRepo:
        full_name = repo["full_name"]
        print(f"[Enrich] {full_name}: fetching repository details...", flush=True)
        repo_detail, _ = self.client.get_json(f"/repos/{full_name}")

        print(f"[Enrich] {full_name}: fetching README...", flush=True)
        readme_text = "" if self.config.skip_readme else self.fetch_readme(full_name)
        print(f"[Enrich] {full_name}: fetching languages...", flush=True)
        languages = self.fetch_languages(full_name)
        print(f"[Enrich] {full_name}: fetching releases...", flush=True)
        releases = self.fetch_releases(full_name)
        print(f"[Enrich] {full_name}: fetching owner profile...", flush=True)
        owner = self.fetch_user_profile(repo_detail["owner"]["login"], None)
        print(f"[Enrich] {full_name}: fetching contributors...", flush=True)
        contributors = [] if self.config.skip_contributors else self.fetch_contributors(full_name)
        print(f"[Enrich] {full_name}: applying exclusion rules...", flush=True)
        external_links = sorted(extract_external_links(readme_text, repo_detail))
        exclusion_flag, exclusion_reason = self.exclusion_rules.evaluate(repo_detail, readme_text)

        candidate = CandidateRepo(
            candidate_type=candidate_type,
            repo_name=repo_detail["name"],
            full_name=full_name,
            github_url=repo_detail["html_url"],
            description=repo_detail.get("description"),
            readme_text=readme_text,
            readme_summary_zh=self.summarizer.summarize(readme_text, repo_detail),
            current_stars=repo_detail.get("stargazers_count") or 0,
            stars_added_3m=stars_added_3m,
            repo_created_at=repo_detail.get("created_at"),
            first_release_at=releases[-1].get("published_at") if releases else None,
            latest_release_at=releases[0].get("published_at") if releases else None,
            release_count=len(releases),
            latest_release_notes=clean_text(releases[0].get("body") or "")[:1000]
            if releases
            else None,
            time_basis="repo_created_at" if candidate_type == "A" else "stars_added_3m",
            forks_count=repo_detail.get("forks_count") or 0,
            watchers_count=repo_detail.get("watchers_count") or 0,
            open_issues_count=repo_detail.get("open_issues_count") or 0,
            primary_language=repo_detail.get("language"),
            languages=languages,
            topics=repo_detail.get("topics") or [],
            license=(repo_detail.get("license") or {}).get("spdx_id"),
            homepage=repo_detail.get("homepage"),
            is_fork=repo_detail.get("fork") or False,
            is_archived=repo_detail.get("archived") or False,
            is_template=repo_detail.get("is_template") or False,
            pushed_at=repo_detail.get("pushed_at"),
            updated_at=repo_detail.get("updated_at"),
            external_links=external_links,
            exclusion_flag=exclusion_flag,
            exclusion_reason=exclusion_reason,
            owner=owner,
            top_contributors=contributors,
            is_star_count_partial=star_count_partial,
        )
        candidate.innovation_judgement = self.innovation_judge.judge(candidate)
        print(f"[Enrich] {full_name}: done.", flush=True)
        return candidate

    def fetch_readme(self, full_name: str) -> str:
        try:
            data, _ = self.client.get_json(f"/repos/{full_name}/readme")
        except GitHubAPIError:
            return ""
        content = data.get("content") or ""
        if data.get("encoding") == "base64":
            return base64.b64decode(content).decode("utf-8", errors="replace")
        return content

    def fetch_languages(self, full_name: str) -> dict[str, int]:
        try:
            data, _ = self.client.get_json(f"/repos/{full_name}/languages")
            return data or {}
        except GitHubAPIError:
            return {}

    def fetch_releases(self, full_name: str) -> list[dict]:
        try:
            return list(self.client.paginate(f"/repos/{full_name}/releases", max_pages=3))
        except GitHubAPIError:
            return []

    def fetch_contributors(self, full_name: str) -> list[DeveloperProfile]:
        contributors: list[DeveloperProfile] = []
        try:
            data, _ = self.client.get_json(
                f"/repos/{full_name}/contributors",
                params={"per_page": self.config.contributors_limit},
            )
        except GitHubAPIError:
            return contributors

        for contributor in data or []:
            login = contributor.get("login")
            if login:
                contributors.append(
                    self.fetch_user_profile(login, contributor.get("contributions"))
                )
        return contributors

    def fetch_user_profile(
        self, username: str, contributions_to_repo: Optional[int]
    ) -> DeveloperProfile:
        try:
            user, _ = self.client.get_json(f"/users/{username}")
        except GitHubAPIError:
            return DeveloperProfile(
                username=username,
                profile_url=f"https://github.com/{username}",
                contributions_to_repo=contributions_to_repo,
            )

        orgs: list[str] = []
        try:
            org_data, _ = self.client.get_json(f"/users/{username}/orgs", params={"per_page": 100})
            orgs = [org.get("login") for org in org_data or [] if org.get("login")]
        except GitHubAPIError:
            pass

        return DeveloperProfile(
            username=username,
            profile_url=user.get("html_url") or f"https://github.com/{username}",
            name=user.get("name"),
            bio=user.get("bio"),
            company=user.get("company"),
            location=user.get("location"),
            email=user.get("email"),
            blog=user.get("blog"),
            twitter_username=user.get("twitter_username"),
            followers=user.get("followers"),
            following=user.get("following"),
            public_repos=user.get("public_repos"),
            account_created_at=user.get("created_at"),
            organizations=orgs,
            contributions_to_repo=contributions_to_repo,
        )
