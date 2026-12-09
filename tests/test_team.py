"""RED tests for project state protection and invite codes."""

from datetime import datetime
import string

import pytest

from app.team import ProjectClosedError, Team


@pytest.mark.parametrize(
    ("status", "now"),
    [
        ("CLOSED", datetime(2026, 12, 1, 12)),
        ("OPEN", datetime(2026, 12, 11, 0)),
    ],
)
@pytest.mark.parametrize("action", ["upload_chat", "submit_assignment", "add_feedback"])
def test_closed_or_expired_project_blocks_all_write_actions(status, now, action):
    team = Team(status=status, final_deadline=datetime(2026, 12, 10))

    with pytest.raises(ProjectClosedError):
        getattr(team, action)(payload={"content": "test"}, now=now)


def test_invite_code_is_six_uppercase_unambiguous_alphanumeric_characters():
    code = Team.generate_invite_code()
    allowed = set(string.ascii_uppercase + string.digits) - set("0OI")

    assert len(code) == 6
    assert set(code) <= allowed
    assert code.isalnum()
    assert code.upper() == code
