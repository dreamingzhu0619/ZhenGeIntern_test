from __future__ import annotations

import os

from config import ScreenerConfig

from .clients.github_client import GitHubAPIError
from .clients.github_client import GitHubClient
from .core.models import CandidateRepo
from .io.exporter import CandidateExporter
from .screening.collector import CandidateCollector
from .screening.enricher import CandidateEnricher
from .screening.innovation import InnovationJudge
from .screening.rules import ExclusionRuleEngine
from .screening.summarizer import ReadmeSummarizer


class ScreeningPipeline:
    """Coordinates collection, enrichment, filtering metadata, and export."""

    def __init__(self, config: ScreenerConfig) -> None:
        token = os.environ.get(config.token_env)
        if not token:
            raise SystemExit(
                f"Missing GitHub token. Set it first, for example:\n"
                f'PowerShell: $env:{config.token_env}="your_token"'
            )

        client = GitHubClient(
            token,
            config.timeout_seconds,
            config.request_sleep_seconds,
            config.max_retries,
            config.ignore_proxy,
        )
        self.config = config
        self.collector = CandidateCollector(client, config)
        self.enricher = CandidateEnricher(
            client=client,
            config=config,
            summarizer=ReadmeSummarizer(),
            exclusion_rules=ExclusionRuleEngine(),
            innovation_judge=InnovationJudge(),
        )
        self.exporter = CandidateExporter(config.output_dir)

    def run(self, mode: str) -> list[CandidateRepo]:
        candidates: list[CandidateRepo] = []
        excluded_candidates: list[CandidateRepo] = []
        failed_repos: list[dict[str, str]] = []
        seen_full_names: set[str] = set()
        print(
            f"[Start] mode={mode}, range={self.config.since}..{self.config.until}, "
            f"limit={self.config.output_limit}, output={self.config.output_dir}",
            flush=True,
        )

        if mode in {"all", "a"}:
            print("[A] Collecting A candidates...", flush=True)
            for index, repo in self.collector.iter_a_repos():
                if len(candidates) >= self.config.output_limit:
                    print(
                        f"[A] Reached valid output limit={self.config.output_limit}. "
                        "Stop A search early.",
                        flush=True,
                    )
                    break

                seen_full_names.add(repo["full_name"])
                print(
                    f"[A] Enriching raw candidate {index}: {repo['full_name']} "
                    f"(kept={len(candidates)}/{self.config.output_limit})",
                    flush=True,
                )
                try:
                    candidate = self.enricher.enrich(repo, "A", None, False)
                except GitHubAPIError as exc:
                    self._record_failed_repo(failed_repos, "A", repo, exc)
                    continue
                if candidate.exclusion_flag:
                    excluded_candidates.append(candidate)
                    print(
                        f"[A] Excluded {candidate.full_name}: {candidate.exclusion_reason}",
                        flush=True,
                    )
                else:
                    candidates.append(candidate)
                    print(
                        f"[A] Kept {candidate.full_name}: "
                        f"{len(candidates)}/{self.config.output_limit}",
                        flush=True,
                    )
            print(
                f"[A] Finished. Kept {len([c for c in candidates if c.candidate_type == 'A'])} "
                f"A repos, excluded {len([c for c in excluded_candidates if c.candidate_type == 'A'])}.",
                flush=True,
            )

        remaining_slots = max(0, self.config.output_limit - len(candidates))
        if mode == "all" and remaining_slots == 0:
            print(
                f"[B] Skip B candidates because A already reached limit={self.config.output_limit}.",
                flush=True,
            )
        if mode in {"all", "b"} and (mode == "b" or remaining_slots > 0):
            target_count = self.config.output_limit if mode == "b" else remaining_slots
            print(
                "[B] Collecting B candidates. This can be slow because stargazers must be counted. "
                f"Need up to {target_count} repos.",
                flush=True,
            )
            b_enriched = 0
            for _, repo, stars_added, partial in self.collector.iter_b_candidates(seen_full_names):
                if len(candidates) >= self.config.output_limit:
                    print(
                        f"[B] Reached valid output limit={self.config.output_limit}. "
                        "Stop B evaluation early.",
                        flush=True,
                    )
                    break

                seen_full_names.add(repo["full_name"])
                b_enriched += 1
                partial_text = "partial" if partial else "complete"
                print(
                    f"[B] Enriching passing candidate {b_enriched}: {repo['full_name']} "
                    f"({stars_added} stars in range, {partial_text})",
                    flush=True,
                )
                try:
                    candidate = self.enricher.enrich(repo, "B", stars_added, partial)
                except GitHubAPIError as exc:
                    self._record_failed_repo(failed_repos, "B", repo, exc)
                    continue
                if candidate.exclusion_flag:
                    excluded_candidates.append(candidate)
                    print(
                        f"[B] Excluded {candidate.full_name}: {candidate.exclusion_reason}",
                        flush=True,
                    )
                else:
                    candidates.append(candidate)
                    print(
                        f"[B] Kept {candidate.full_name}: "
                        f"{len(candidates)}/{self.config.output_limit}",
                        flush=True,
                    )
            print(
                f"[B] Finished. Kept {len([c for c in candidates if c.candidate_type == 'B'])} "
                f"B repos, excluded {len([c for c in excluded_candidates if c.candidate_type == 'B'])}.",
                flush=True,
            )

        candidates = sorted(candidates, key=lambda item: item.current_stars, reverse=True)
        candidates = candidates[: self.config.output_limit]
        print("[Export] Writing CSV and JSON files...", flush=True)
        self.exporter.export(candidates, excluded_candidates=excluded_candidates)
        self.exporter.write_failed_repos(failed_repos)
        print(
            f"[Done] Exported {len(candidates)} kept candidates and "
            f"{len(excluded_candidates)} excluded repos and {len(failed_repos)} failed repos "
            f"to {self.config.output_dir}",
            flush=True,
        )
        return candidates

    def _record_failed_repo(
        self,
        failed_repos: list[dict[str, str]],
        candidate_type: str,
        repo: dict,
        exc: Exception,
    ) -> None:
        full_name = repo.get("full_name", "")
        error_message = str(exc).replace("\n", " ")[:1000]
        failed_repos.append(
            {
                "candidate_type": candidate_type,
                "full_name": full_name,
                "github_url": repo.get("html_url", ""),
                "error": error_message,
            }
        )
        print(
            f"[Error] Skip {candidate_type} repo {full_name}: {error_message}",
            flush=True,
        )
