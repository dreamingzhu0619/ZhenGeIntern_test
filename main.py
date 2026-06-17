from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path

from config import (
    DEFAULT_CONTRIBUTORS_LIMIT,
    DEFAULT_MAX_A_PAGES,
    DEFAULT_MAX_B_REPOS,
    DEFAULT_MAX_STARGAZER_PAGES,
    DEFAULT_MAX_RETRIES,
    DEFAULT_OUTPUT_DIR,
    DEFAULT_OUTPUT_LIMIT,
    DEFAULT_REQUEST_SLEEP_SECONDS,
    DEFAULT_SINCE,
    DEFAULT_TIMEOUT_SECONDS,
    DEFAULT_UNTIL,
    TOKEN_ENV,
    ScreenerConfig,
)
from github_screener.pipeline import ScreeningPipeline


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Collect GitHub candidate repositories for manual screening."
    )
    parser.add_argument("--mode", choices=["all", "a", "b"], default="all")
    parser.add_argument("--since", default=DEFAULT_SINCE, help="Start date, YYYY-MM-DD")
    parser.add_argument("--until", default=DEFAULT_UNTIL, help="End date, YYYY-MM-DD")
    parser.add_argument("--output-dir", default=DEFAULT_OUTPUT_DIR)
    parser.add_argument(
        "--limit",
        type=int,
        default=DEFAULT_OUTPUT_LIMIT,
        help="Maximum number of final candidate projects to export.",
    )
    parser.add_argument("--token-env", default=TOKEN_ENV)
    parser.add_argument("--max-a-pages", type=int, default=DEFAULT_MAX_A_PAGES)
    parser.add_argument("--max-b-repos", type=int, default=DEFAULT_MAX_B_REPOS)
    parser.add_argument("--max-stargazer-pages", type=int, default=DEFAULT_MAX_STARGAZER_PAGES)
    parser.add_argument("--contributors-limit", type=int, default=DEFAULT_CONTRIBUTORS_LIMIT)
    parser.add_argument("--request-sleep-seconds", type=float, default=DEFAULT_REQUEST_SLEEP_SECONDS)
    parser.add_argument("--timeout-seconds", type=int, default=DEFAULT_TIMEOUT_SECONDS)
    parser.add_argument("--max-retries", type=int, default=DEFAULT_MAX_RETRIES)
    parser.add_argument(
        "--ignore-proxy",
        action="store_true",
        help="Ignore HTTP_PROXY/HTTPS_PROXY/ALL_PROXY for GitHub requests.",
    )
    parser.add_argument("--skip-readme", action="store_true")
    parser.add_argument("--skip-contributors", action="store_true")
    return parser.parse_args(argv)


def build_config(args: argparse.Namespace) -> ScreenerConfig:
    if args.limit <= 0:
        raise SystemExit("--limit must be a positive integer.")

    return ScreenerConfig(
        since=dt.date.fromisoformat(args.since),
        until=dt.date.fromisoformat(args.until),
        output_dir=Path(args.output_dir),
        output_limit=args.limit,
        token_env=args.token_env,
        max_a_pages=args.max_a_pages,
        max_b_repos=args.max_b_repos,
        max_stargazer_pages=args.max_stargazer_pages,
        contributors_limit=args.contributors_limit,
        request_sleep_seconds=args.request_sleep_seconds,
        timeout_seconds=args.timeout_seconds,
        max_retries=args.max_retries,
        ignore_proxy=args.ignore_proxy,
        skip_readme=args.skip_readme,
        skip_contributors=args.skip_contributors,
    )


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    config = build_config(args)
    pipeline = ScreeningPipeline(config)
    pipeline.run(args.mode)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
