from __future__ import annotations

from ..core.utils import clean_text, first_meaningful_sentence


class ReadmeSummarizer:
    """Deterministic Chinese README summary.

    This is intentionally conservative: it summarizes observable README and
    repository metadata, but does not judge innovation, investment value,
    developer ethnicity, or developer age.
    """

    def summarize(self, readme_text: str, repo: dict) -> str:
        description = clean_text(repo.get("description") or "")
        language = repo.get("language") or "未知语言"
        topics = ", ".join(repo.get("topics") or [])
        first_sentence = first_meaningful_sentence(readme_text)

        features = first_sentence or description or "README 暂未提供足够清晰的功能描述"
        topic_text = f"；相关主题包括 {topics}" if topics else ""
        return (
            f"该项目是一个主要使用 {language} 的开源项目，"
            f"项目描述为：{description or '暂无描述'}。"
            f"README 中可见的核心信息是：{features}{topic_text}。"
        )[:500]
