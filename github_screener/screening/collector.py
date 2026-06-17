from __future__ import annotations

import datetime as dt

from config import ScreenerConfig

from ..clients.github_client import GitHubClient
from ..core.utils import page_number_from_url, parse_github_datetime, parse_link_rel


class CandidateCollector:
    """Searches GitHub for A and B candidate pools."""

    def __init__(self, client: GitHubClient, config: ScreenerConfig) -> None:
        self.client = client
        self.config = config

    def iter_a_repos(self):
        query = (
            f"stars:>=1000 created:{self.config.since.isoformat()}.."
            f"{self.config.until.isoformat()} fork:false archived:false"
        )
        print(f"[A] GitHub Search query: {query}", flush=True)
        for index, repo in enumerate(
            self.client.paginate(
                "/search/repositories",
                params={"q": query, "sort": "stars", "order": "desc"},
                max_pages=self.config.max_a_pages,
            ),
            start=1,
        ):
            print(
                f"[A] Found {index}: {repo['full_name']} "
                f"({repo.get('stargazers_count', 0)} stars)",
                flush=True,
            )
            yield index, repo

    def collect_a(self, limit: int | None = None) -> list[dict]:
        repos = []
        for _, repo in self.iter_a_repos():
            repos.append(repo)
            if limit is not None and len(repos) >= limit:
                print(f"[A] Reached limit={limit}. Stop A search early.", flush=True)
                break
        print(f"[A] Search finished. Found {len(repos)} repos.", flush=True)
        return repos

    def iter_b_seed_repos(self):
        one_year_before = self.config.until - dt.timedelta(days=365)
        query = (
            f"stars:>=1000 pushed:>={one_year_before.isoformat()} "
            "fork:false archived:false"
        )
        print(f"[B] Seed GitHub Search query: {query}", flush=True)
        for index, repo in enumerate(
            self.client.paginate(
                "/search/repositories",
                params={"q": query, "sort": "stars", "order": "desc"},
                max_pages=max(1, (self.config.max_b_repos + 99) // 100),
            ),
            start=1,
        ):
            print(
                f"[B] Seed {index}/{self.config.max_b_repos}: {repo['full_name']} "
                f"({repo.get('stargazers_count', 0)} stars)",
                flush=True,
            )
            yield index, repo
            if index >= self.config.max_b_repos:
                break

    def collect_b_seed_repos(self) -> list[dict]:
        repos = [repo for _, repo in self.iter_b_seed_repos()]
        print(f"[B] Seed search finished. Will evaluate {len(repos)} repos.", flush=True)
        return repos

    def stars_added_in_range(self, full_name: str) -> tuple[int, bool]:
        since_dt = dt.datetime.combine(self.config.since, dt.time.min, tzinfo=dt.timezone.utc)
        until_dt = dt.datetime.combine(self.config.until, dt.time.max, tzinfo=dt.timezone.utc)
        count = 0
        pages_scanned = 0

        first_page, headers = self.client.get_json(
            f"/repos/{full_name}/stargazers",
            params={"per_page": 100, "page": 1},
            accept="application/vnd.github.star+json",
        )
        last_page = page_number_from_url(parse_link_rel(headers.get("Link", ""), "last")) or 1
        print(
            f"[B] Counting recent stars for {full_name}: "
            f"last_page={last_page}, max_scan_pages={self.config.max_stargazer_pages}",
            flush=True,
        )

        for page in range(last_page, 0, -1):
            if pages_scanned >= self.config.max_stargazer_pages:
                print(
                    f"[B] Partial star count for {full_name}: "
                    f"{count} stars in range after {pages_scanned} pages.",
                    flush=True,
                )
                return count, True

            if page == 1:
                items = first_page or []
            else:
                items, _ = self.client.get_json(
                    f"/repos/{full_name}/stargazers",
                    params={"per_page": 100, "page": page},
                    accept="application/vnd.github.star+json",
                )

            pages_scanned += 1
            if pages_scanned == 1 or pages_scanned % 5 == 0:
                print(
                    f"[B] {full_name}: scanned {pages_scanned} stargazer pages, "
                    f"current in-range count={count}",
                    flush=True,
                )
            starred_times = [
                parse_github_datetime(item["starred_at"])
                for item in items or []
                if item.get("starred_at")
            ]
            if not starred_times:
                continue

            newest = max(starred_times)
            oldest = min(starred_times)
            if newest < since_dt:
                print(
                    f"[B] Finished {full_name}: {count} stars in range "
                    f"after {pages_scanned} pages.",
                    flush=True,
                )
                return count, False
            if oldest > until_dt:
                continue

            count += sum(1 for starred_at in starred_times if since_dt <= starred_at <= until_dt)

        print(
            f"[B] Finished {full_name}: {count} stars in range "
            f"after {pages_scanned} pages.",
            flush=True,
        )
        return count, False

    def iter_b_candidates(
        self,
        existing_full_names: set[str],
    ):
        for index, repo in self.iter_b_seed_repos():
            full_name = repo["full_name"]
            if full_name in existing_full_names:
                print(f"[B] Skip seed {index} {full_name}: already in A.", flush=True)
                continue
            print(f"[B] Evaluate seed {index}: {full_name}", flush=True)
            stars_added, partial = self.stars_added_in_range(full_name)
            if stars_added >= 1000:
                print(f"[B] Keep {full_name}: {stars_added} stars in range.", flush=True)
                yield index, repo, stars_added, partial
            else:
                print(f"[B] Drop {full_name}: {stars_added} stars in range.", flush=True)

    def collect_b(
        self,
        existing_full_names: set[str],
        target_count: int | None = None,
    ) -> list[tuple[dict, int, bool]]:
        candidates: list[tuple[dict, int, bool]] = []
        evaluated = 0
        for _, repo, stars_added, partial in self.iter_b_candidates(existing_full_names):
            evaluated += 1
            candidates.append((repo, stars_added, partial))
            if target_count is not None and len(candidates) >= target_count:
                print(
                    f"[B] Reached target_count={target_count}. Stop B evaluation early.",
                    flush=True,
                )
                break
        print(
            f"[B] Evaluation finished. Kept/evaluated {evaluated} passing repos, "
            f"kept {len(candidates)} repos.",
            flush=True,
        )
        return candidates
