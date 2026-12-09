"""RED integration tests for the FairPlay HTTP API."""

from fastapi.testclient import TestClient

from app import main


client = TestClient(main.app)


def test_create_room_returns_room_id_and_six_character_invite_code():
    response = client.post(
        "/api/rooms",
        json={"name": "캡스톤 팀", "final_deadline": "2026-12-31T18:00:00"},
    )

    assert response.status_code == 201
    body = response.json()
    assert isinstance(body["room_id"], str)
    assert len(body["invite_code"]) == 6


def test_chat_upload_returns_parser_rr_and_speech_report(monkeypatch):
    room = client.post(
        "/api/rooms",
        json={"name": "채팅 테스트", "final_deadline": "2026-12-31T18:00:00"},
    ).json()

    class FakeChatParser:
        def parse(self, text):
            assert "발표자료 맡을게요" in text
            return {
                "rr": [{"assignee": "민수", "task": "발표자료"}],
                "speech": {"민수": {"valid_count": 1}},
            }

    monkeypatch.setattr(main, "chat_parser", FakeChatParser())
    response = client.post(
        f"/api/rooms/{room['room_id']}/chat",
        json={"text": "[2026-12-01 10:00] 민수: 발표자료 맡을게요"},
    )

    assert response.status_code == 200
    assert response.json()["rr"][0]["assignee"] == "민수"
    assert response.json()["speech"]["민수"]["valid_count"] == 1


def test_submission_and_feedback_are_reflected_in_dashboard(monkeypatch):
    room = client.post(
        "/api/rooms",
        json={"name": "평가 테스트", "final_deadline": "2026-12-31T18:00:00"},
    ).json()

    class FakeEvaluator:
        def dashboard(self, submissions):
            assert submissions
            return [{"member": "민수", "score": 80, "status": "정상"}]

    monkeypatch.setattr(main, "evaluator", FakeEvaluator())
    response = client.post(
        f"/api/rooms/{room['room_id']}/submissions",
        json={
            "member": "민수",
            "rr_id": "rr-1",
            "text": "발표자료 제출",
            "peer_feedback": {"author": "지영", "text": "완벽함"},
        },
    )

    assert response.status_code == 201
    dashboard = client.get(f"/api/rooms/{room['room_id']}/dashboard")
    assert dashboard.status_code == 200
    assert dashboard.json()["members"] == [
        {"member": "민수", "score": 80, "status": "정상"}
    ]


def test_closed_room_blocks_chat_and_submission():
    room = client.post(
        "/api/rooms",
        json={"name": "종료 테스트", "final_deadline": "2026-12-31T18:00:00"},
    ).json()
    room_id = room["room_id"]

    assert client.post(f"/api/rooms/{room_id}/close").status_code == 200
    for path, payload in [
        (f"/api/rooms/{room_id}/chat", {"text": "새 대화"}),
        (f"/api/rooms/{room_id}/submissions", {"member": "민수", "text": "제출"}),
    ]:
        assert client.post(path, json=payload).status_code in {400, 403}
