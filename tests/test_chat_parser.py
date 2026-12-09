"""RED tests for chat parsing and LLM-output validation."""

import json

import pytest

from app.chat_parser import ChatParser


CHAT = """[2026-12-01 10:00] 민수: 제가 발표자료 맡을게요\n[2026-12-01 10:01] 지영: 네, 제가 조사할게요\n[2026-12-01 10:02] 민수: ㅇㅇ\n[2026-12-01 10:03] 지영: 좋아요\n"""


def parser_with(*responses: str) -> ChatParser:
    """Create a parser whose LLM response sequence is deterministic."""

    response_iter = iter(responses)
    return ChatParser(llm=lambda _prompt: next(response_iter))


def test_discards_rr_with_assignee_not_in_chat_participants():
    llm_response = json.dumps(
        {
            "rr": [
                {
                    "assignee": "가짜회원",
                    "task": "발표자료 작성",
                    "deadline": "2026-12-05",
                    "quote": "제가 발표자료 맡을게요",
                }
            ]
        },
        ensure_ascii=False,
    )

    report = parser_with(llm_response).parse(CHAT)

    assert report["rr"] == []
    assert report["discarded"] == [{"reason": "unknown_member", "item": report["discarded"][0]["item"]}]


def test_discards_rr_when_quote_does_not_exist_in_original_chat():
    llm_response = json.dumps(
        {
            "rr": [
                {
                    "assignee": "민수",
                    "task": "발표자료 작성",
                    "deadline": "2026-12-05",
                    "quote": "원문에 없는 약속입니다",
                }
            ]
        },
        ensure_ascii=False,
    )

    report = parser_with(llm_response).parse(CHAT)

    assert report["rr"] == []
    assert report["discarded"][0]["reason"] == "no_evidence"


@pytest.mark.parametrize("message", ["ㅇㅇ", "넵", "ㅋㅋ", "좋아요", " 가 나 "])
def test_excludes_short_or_acknowledgement_messages_from_valid_speech(message):
    chat = f"[2026-12-01 10:00] 민수: {message}\n"

    report = ChatParser(llm=lambda _prompt: "{\"rr\": []}").parse(chat)

    assert report["speech"]["민수"]["valid_count"] == 0


def test_uses_regex_fallback_after_two_consecutive_json_parse_failures():
    chat = (
        "[2026-12-01 10:00] 민수: 발표자료는 제가 맡을게요\n"
        "[2026-12-01 10:01] 지영: 금요일까지 조사 결과를 정리할게요\n"
        "[2026-12-01 10:02] 민수: 네\n"
    )

    parser = parser_with("not json", "still not json")
    report = parser.parse(chat)

    assert report["fallback"] is True
    assert report["speech"]["민수"]["valid_count"] == 1
    assert report["speech"]["지영"]["valid_count"] == 1
    assert report["actions"] == [
        {"speaker": "민수", "text": "발표자료는 제가 맡을게요"},
        {"speaker": "지영", "text": "금요일까지 조사 결과를 정리할게요"},
    ]
