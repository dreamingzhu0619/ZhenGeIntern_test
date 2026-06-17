from __future__ import annotations

from typing import Any, Optional

from ..core.models import CandidateRepo


class InnovationJudge:
    """Extension point for later innovation judgement.

    The first-stage pipeline always returns None. A later Agent can implement
    this interface with richer evidence collection and judgement criteria.
    """

    def judge(self, candidate: CandidateRepo) -> Optional[dict[str, Any]]:
        return None
