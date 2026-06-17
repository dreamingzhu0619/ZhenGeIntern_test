from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from pathlib import Path


# Do not put the real token in this file.
# Set it in PowerShell before running:
# $env:GITHUB_TOKEN="your_token"
TOKEN_ENV = "GITHUB_TOKEN"
PROJECT_DIR = Path(__file__).resolve().parent

DEFAULT_SINCE = "2026-03-16"
DEFAULT_UNTIL = "2026-06-16"
DEFAULT_OUTPUT_DIR = str(PROJECT_DIR / "outputs")

DEFAULT_OUTPUT_LIMIT = 30
DEFAULT_MAX_A_PAGES = 10
DEFAULT_MAX_B_REPOS = 200
DEFAULT_MAX_STARGAZER_PAGES = 30
DEFAULT_CONTRIBUTORS_LIMIT = 5
DEFAULT_REQUEST_SLEEP_SECONDS = 0.2
DEFAULT_TIMEOUT_SECONDS = 30
DEFAULT_MAX_RETRIES = 3


@dataclass(frozen=True)
class ScreenerConfig:
    since: dt.date
    until: dt.date
    output_dir: Path
    output_limit: int = DEFAULT_OUTPUT_LIMIT
    token_env: str = TOKEN_ENV
    max_a_pages: int = DEFAULT_MAX_A_PAGES
    max_b_repos: int = DEFAULT_MAX_B_REPOS
    max_stargazer_pages: int = DEFAULT_MAX_STARGAZER_PAGES
    contributors_limit: int = DEFAULT_CONTRIBUTORS_LIMIT
    request_sleep_seconds: float = DEFAULT_REQUEST_SLEEP_SECONDS
    timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS
    max_retries: int = DEFAULT_MAX_RETRIES
    ignore_proxy: bool = False
    skip_readme: bool = False
    skip_contributors: bool = False
