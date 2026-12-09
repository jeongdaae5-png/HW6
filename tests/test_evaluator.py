"""RED tests for FairPlay evaluation rules."""

from datetime import datetime

from app.evaluator import (
    contribution_status,
    feedback_bonus,
    final_review_status,
    execution_score,
)


def test_late_submission_receives_half_of_base_execution_score():
    score = execution_score(
        base_score=80,
        submitted_at=datetime(2026, 12, 6, 10),
        deadline=datetime(2026, 12, 5, 18),
    )

    assert score == 40


def test_at_least_half_negative_peer_reviews_downgrade_final_status():
    status = final_review_status(
        llm_score=95,
        peer_reviews=["완벽함", "수정 필요", "미흡", "완벽함"],
    )

    assert status == "재검토 필요"


def test_concrete_feedback_awards_five_points_excluding_self_noise_and_caps_at_15():
    feedback = [
        {"author": "민수", "target": "지영", "text": "방법론 설명에 실험 조건과 비교 기준을 추가하면 결과의 신뢰도가 높아질 것 같아요."},
        {"author": "민수", "target": "현우", "text": "결론에 한계점과 후속 연구 방향을 구체적으로 정리해 주세요."},
        {"author": "민수", "target": "수진", "text": "표의 단위를 통일하고 출처를 각주로 명시하면 독자가 결과를 더 쉽게 검증할 수 있어요."},
        {"author": "민수", "target": "지영", "text": "ㅋㅋㅋㅋㅋㅋㅋㅋㅋㅋㅋㅋㅋㅋㅋㅋ"},
        {"author": "민수", "target": "민수", "text": "본인 과제에는 충분히 구체적인 수정 의견을 남깁니다."},
    ]

    assert feedback_bonus(author="민수", own_task="민수", feedback=feedback) == 15


def test_low_contribution_or_two_missing_rr_marks_free_rider_warning():
    assert contribution_status(score=10, team_scores=[50, 60, 40], missing_rr_count=0) == "무임승차 주의"
    assert contribution_status(score=80, team_scores=[50, 60, 40], missing_rr_count=2) == "무임승차 주의"
