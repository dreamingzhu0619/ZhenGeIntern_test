from __future__ import annotations

import re

from ..core.utils import clean_text


class ExclusionRuleEngine:
    """Flags clearly out-of-scope repositories without subjective judgement."""

    KEYWORDS = {
        "awesome": "名称、描述或主题包含 awesome，疑似资源合集",
        "bookmark": "名称、描述或主题包含 bookmark，疑似书签/导航列表",
        "bookmarks": "名称、描述或主题包含 bookmarks，疑似书签/导航列表",
        "list": "名称、描述或主题包含 list，疑似列表型项目",
        "resources": "名称、描述或主题包含 resources，疑似资源汇总",
        "resource": "名称、描述或主题包含 resource，疑似资源汇总",
        "tutorial": "名称、描述或主题包含 tutorial，疑似教程",
        "course": "名称、描述或主题包含 course，疑似课程",
        "learn": "名称、描述或主题包含 learn，疑似学习资料",
        "learning": "名称、描述或主题包含 learning，疑似学习资料",
        "notes": "名称、描述或主题包含 notes，疑似笔记",
        "paper-list": "名称、描述或主题包含 paper-list，疑似论文列表",
        "papers": "名称、描述或主题包含 papers，疑似论文列表",
        "prompt": "名称、描述或主题包含 prompt，疑似提示词合集",
        "prompts": "名称、描述或主题包含 prompts，疑似提示词合集",
        "template": "名称、描述或主题包含 template，疑似模板项目",
        "boilerplate": "名称、描述或主题包含 boilerplate，疑似脚手架/模板项目",
    }

    README_ONLY_HINTS = {
        "awesome ": "README 包含 awesome，疑似资源合集",
        "curated list": "README 包含 curated list，疑似精选列表",
        "collection of": "README 包含 collection of，疑似合集",
        "resources for": "README 包含 resources for，疑似资源汇总",
        "tutorial": "README 包含 tutorial，疑似教程",
        "course": "README 包含 course，疑似课程",
        "学习资料": "README 包含学习资料，疑似资料汇总",
        "资源汇总": "README 包含资源汇总，疑似资料汇总",
        "论文列表": "README 包含论文列表，疑似论文汇总",
        "提示词": "README 包含提示词，疑似提示词合集",
        "模板": "README 包含模板，疑似模板项目",
    }

    def evaluate(self, repo: dict, readme_text: str) -> tuple[bool, str]:
        reasons: list[str] = []
        name = f"{repo.get('name', '')} {repo.get('full_name', '')}".lower()
        description = (repo.get("description") or "").lower()
        homepage = (repo.get("homepage") or "").lower()
        topics = " ".join(repo.get("topics") or []).lower()
        haystack = " ".join([name, description, homepage, topics])

        if repo.get("fork"):
            reasons.append("仓库是 fork，不作为第一阶段候选")
        if repo.get("archived"):
            reasons.append("仓库已归档")
        if repo.get("is_template"):
            reasons.append("仓库被标记为模板仓库")

        for keyword, reason in self.KEYWORDS.items():
            if re.search(rf"\b{re.escape(keyword)}\b", haystack):
                reasons.append(reason)
                break

        readme_head = clean_text(readme_text[:3000]).lower()
        for hint, reason in self.README_ONLY_HINTS.items():
            if hint in readme_head:
                reasons.append(reason)
                break

        return bool(reasons), "；".join(reasons)
