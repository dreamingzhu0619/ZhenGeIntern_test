from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class DeveloperProfile:
    username: str
    profile_url: str
    name: Optional[str] = None
    bio: Optional[str] = None
    company: Optional[str] = None
    location: Optional[str] = None
    email: Optional[str] = None
    blog: Optional[str] = None
    twitter_username: Optional[str] = None
    followers: Optional[int] = None
    following: Optional[int] = None
    public_repos: Optional[int] = None
    account_created_at: Optional[str] = None
    organizations: list[str] = field(default_factory=list)
    contributions_to_repo: Optional[int] = None


@dataclass
class CandidateRepo:
    candidate_type: str
    repo_name: str
    full_name: str
    github_url: str
    description: Optional[str]
    readme_text: str = ""
    readme_summary_zh: str = ""
    current_stars: int = 0
    stars_added_3m: Optional[int] = None
    repo_created_at: Optional[str] = None
    first_release_at: Optional[str] = None
    latest_release_at: Optional[str] = None
    release_count: int = 0
    latest_release_notes: Optional[str] = None
    time_basis: str = ""
    forks_count: int = 0
    watchers_count: int = 0
    open_issues_count: int = 0
    primary_language: Optional[str] = None
    languages: dict[str, int] = field(default_factory=dict)
    topics: list[str] = field(default_factory=list)
    license: Optional[str] = None
    homepage: Optional[str] = None
    is_fork: bool = False
    is_archived: bool = False
    is_template: bool = False
    pushed_at: Optional[str] = None
    updated_at: Optional[str] = None
    external_links: list[str] = field(default_factory=list)
    exclusion_flag: bool = False
    exclusion_reason: str = ""
    owner: Optional[DeveloperProfile] = None
    top_contributors: list[DeveloperProfile] = field(default_factory=list)
    innovation_judgement: Optional[dict[str, Any]] = None
    is_star_count_partial: bool = False
