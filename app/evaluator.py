"""Pure evaluation rules for FairPlay."""

from datetime import datetime
import re
from typing import Iterable


def execution_score(
    base_score: float,
    submitted_at: datetime,
    deadline: datetime,
) -> float:
    """Return half the base score when submission is late."""

    return base_score * 0.5 if submitted_at > deadline else base_score


def final_review_status(llm_score: int, peer_reviews: Iterable[str]) -> str:
    """Downgrade when at least half of peer reviews are negative."""

    reviews = list(peer_reviews)
    negative = sum(review in {"수정 필요", "미흡"} for review in reviews)
    if reviews and negative * 2 >= len(reviews):
        return "재검토 필요"
    return "정상"


def feedback_bonus(author: str, own_task: str, feedback: Iterable[dict]) -> int:
    """Award five points per qualifying feedback, capped at fifteen."""

    bonus = 0
    for item in feedback:
        text = item.get("text", "")
        compact = re.sub(r"\s+", "", text)
        repeated = compact and len(set(compact)) == 1
        qualifies = (
            item.get("author") == author
            and item.get("target") != own_task
            and len(compact) >= 15
            and not repeated
        )
        if qualifies:
            bonus += 5
    return min(bonus, 15)


def contribution_status(
    score: float,
    team_scores: Iterable[float],
    missing_rr_count: int,
) -> str:
    """Return the free-rider warning status when either threshold is met."""

    scores = list(team_scores)
    average = sum(scores) / len(scores) if scores else 0
    if missing_rr_count >= 2 or score < average * 0.4:
        return "무임승차 주의"
    return "정상"
