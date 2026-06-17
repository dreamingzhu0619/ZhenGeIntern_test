from __future__ import annotations

import csv
import dataclasses
import json
from pathlib import Path
from typing import Any

from ..core.models import CandidateRepo


class CandidateExporter:
    CSV_COLUMNS = [
        "candidate_type",
        "repo_name",
        "full_name",
        "github_url",
        "description",
        "readme_text",
        "readme_summary_zh",
        "current_stars",
        "stars_added_3m",
        "repo_created_at",
        "first_release_at",
        "latest_release_at",
        "release_count",
        "latest_release_notes",
        "time_basis",
        "forks_count",
        "watchers_count",
        "open_issues_count",
        "primary_language",
        "languages",
        "topics",
        "license",
        "homepage",
        "is_fork",
        "is_archived",
        "is_template",
        "pushed_at",
        "updated_at",
        "external_links",
        "exclusion_flag",
        "exclusion_reason",
        "is_star_count_partial",
        "owner",
        "top_contributors",
        "innovation_judgement",
    ]

    CSV_HEADER_ZH = {
        "candidate_type": "候选类型",
        "repo_name": "仓库名称",
        "full_name": "仓库完整名称",
        "github_url": "GitHub 链接",
        "description": "项目描述",
        "readme_text": "README 原文",
        "readme_summary_zh": "README 中文摘要",
        "current_stars": "当前 Stars",
        "stars_added_3m": "近三个月新增 Stars",
        "repo_created_at": "仓库创建时间",
        "first_release_at": "首次 Release 时间",
        "latest_release_at": "最新 Release 时间",
        "release_count": "Release 数量",
        "latest_release_notes": "最新 Release 说明",
        "time_basis": "入选时间依据",
        "forks_count": "Fork 数",
        "watchers_count": "Watchers 数",
        "open_issues_count": "Open Issues 数",
        "primary_language": "主要语言",
        "languages": "语言分布",
        "topics": "主题标签",
        "license": "许可证",
        "homepage": "项目主页",
        "is_fork": "是否 Fork",
        "is_archived": "是否归档",
        "is_template": "是否模板仓库",
        "pushed_at": "最近 Push 时间",
        "updated_at": "最近更新时间",
        "external_links": "外部链接",
        "exclusion_flag": "是否明显排除",
        "exclusion_reason": "明显排除原因",
        "is_star_count_partial": "Stars 统计是否不完整",
        "owner": "仓库 Owner 信息",
        "top_contributors": "主要贡献者信息",
        "innovation_judgement": "创新性判断预留字段",
    }
    FAILED_REPO_COLUMNS = ["candidate_type", "full_name", "github_url", "error"]
    FAILED_REPO_HEADER_ZH = {
        "candidate_type": "候选类型",
        "full_name": "仓库完整名称",
        "github_url": "GitHub 链接",
        "error": "失败原因",
    }

    VALUE_ZH = {
        "candidate_type": {"A": "A 类：近三个月新建且当前 Stars >= 1000", "B": "B 类：近三个月新增 Stars >= 1000"},
        "time_basis": {"repo_created_at": "仓库创建时间", "stars_added_3m": "近三个月新增 Stars"},
        "exclusion_flag": {True: "是", False: "否"},
        "is_star_count_partial": {True: "是", False: "否"},
        "is_fork": {True: "是", False: "否"},
        "is_archived": {True: "是", False: "否"},
        "is_template": {True: "是", False: "否"},
    }

    def __init__(self, output_dir: Path) -> None:
        self.output_dir = output_dir

    def export(
        self,
        candidates: list[CandidateRepo],
        excluded_candidates: list[CandidateRepo] | None = None,
    ) -> None:
        self.output_dir.mkdir(parents=True, exist_ok=True)
        excluded_candidates = excluded_candidates or []
        a_candidates = [item for item in candidates if item.candidate_type == "A"]
        b_candidates = [item for item in candidates if item.candidate_type == "B"]

        self.write_csv(self.output_dir / "github_candidates_A.csv", a_candidates)
        self.write_csv(self.output_dir / "github_candidates_B.csv", b_candidates)
        self.write_csv(self.output_dir / "excluded_repos.csv", excluded_candidates)
        self.write_json(self.output_dir / "github_candidates_full.json", candidates)

    def write_failed_repos(self, failed_repos: list[dict[str, str]]) -> None:
        self.output_dir.mkdir(parents=True, exist_ok=True)
        path = self.output_dir / "failed_repos.csv"
        fieldnames = [self.FAILED_REPO_HEADER_ZH[key] for key in self.FAILED_REPO_COLUMNS]
        with path.open("w", newline="", encoding="utf-8-sig") as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()
            for repo in failed_repos:
                row = {
                    self.FAILED_REPO_HEADER_ZH[key]: repo.get(key, "")
                    for key in self.FAILED_REPO_COLUMNS
                }
                candidate_type = row[self.FAILED_REPO_HEADER_ZH["candidate_type"]]
                if candidate_type in self.VALUE_ZH["candidate_type"]:
                    row[self.FAILED_REPO_HEADER_ZH["candidate_type"]] = self.VALUE_ZH[
                        "candidate_type"
                    ][candidate_type]
                writer.writerow(row)

    def write_csv(self, path: Path, candidates: list[CandidateRepo]) -> None:
        fieldnames = [self.CSV_HEADER_ZH[key] for key in self.CSV_COLUMNS]
        with path.open("w", newline="", encoding="utf-8-sig") as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()
            for candidate in candidates:
                row = self.to_chinese_row(candidate)
                writer.writerow(row)

    def write_json(self, path: Path, candidates: list[CandidateRepo]) -> None:
        with path.open("w", encoding="utf-8") as file:
            json.dump([self.to_dict(item) for item in candidates], file, ensure_ascii=False, indent=2)

    def to_chinese_row(self, candidate: CandidateRepo) -> dict[str, Any]:
        row = self.to_flat_row(candidate)
        return {self.CSV_HEADER_ZH[key]: row.get(key) for key in self.CSV_COLUMNS}

    def to_flat_row(self, candidate: CandidateRepo) -> dict[str, Any]:
        data = self.to_dict(candidate)
        for key in [
            "languages",
            "topics",
            "external_links",
            "owner",
            "top_contributors",
            "innovation_judgement",
        ]:
            data[key] = json.dumps(data.get(key), ensure_ascii=False)

        for key, mapping in self.VALUE_ZH.items():
            if data.get(key) in mapping:
                data[key] = mapping[data[key]]
        return data

    def to_dict(self, candidate: CandidateRepo) -> dict[str, Any]:
        return dataclasses.asdict(candidate)
