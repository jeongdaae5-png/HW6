"""Pure project state and team invite-code logic."""

from datetime import datetime
import secrets
import string


class ProjectClosedError(RuntimeError):
    """Raised when a write is attempted on a closed or expired project."""


class Team:
    def __init__(self, status: str, final_deadline: datetime):
        self.status = status
        self.final_deadline = final_deadline

    def _ensure_open(self, now: datetime) -> None:
        if self.status == "CLOSED" or now > self.final_deadline:
            raise ProjectClosedError("project is closed")

    def upload_chat(self, payload: dict, now: datetime) -> None:
        self._ensure_open(now)

    def submit_assignment(self, payload: dict, now: datetime) -> None:
        self._ensure_open(now)

    def add_feedback(self, payload: dict, now: datetime) -> None:
        self._ensure_open(now)

    @staticmethod
    def generate_invite_code() -> str:
        alphabet = string.ascii_uppercase + string.digits
        alphabet = alphabet.translate(str.maketrans("", "", "0OI"))
        return "".join(secrets.choice(alphabet) for _ in range(6))
