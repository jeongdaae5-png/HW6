"""Pure chat parsing, LLM validation, and deterministic fallback logic."""

import json
import re
from collections import defaultdict
from typing import Callable


_MESSAGE = re.compile(r"^\[[^]]+\]\s*([^:]+):\s*(.*)$", re.MULTILINE)
_ACTION = re.compile(r"(?:할게요|까지|맡을게요)")
_ACKNOWLEDGEMENTS = {"ㅇㅇ", "넵", "ㅋㅋ", "좋아요"}


class ChatParser:
    def __init__(self, llm: Callable[[str], str]):
        self.llm = llm

    def parse(self, chat: str) -> dict:
        messages = _MESSAGE.findall(chat)
        speech = self._speech(messages)

        response = None
        for _ in range(2):
            try:
                response = json.loads(self.llm(chat))
                break
            except (json.JSONDecodeError, TypeError, StopIteration):
                pass

        if response is None:
            return {
                "rr": [],
                "discarded": [],
                "speech": speech,
                "actions": [
                    {"speaker": speaker, "text": text}
                    for speaker, text in messages
                    if _ACTION.search(text)
                ],
                "fallback": True,
            }

        participants = {speaker for speaker, _ in messages}
        rr = []
        discarded = []
        for item in response.get("rr", []):
            if item.get("assignee") not in participants:
                discarded.append({"reason": "unknown_member", "item": item})
            elif item.get("quote") not in chat:
                discarded.append({"reason": "no_evidence", "item": item})
            else:
                rr.append(item)

        return {"rr": rr, "discarded": discarded, "speech": speech, "fallback": False}

    @staticmethod
    def _speech(messages: list[tuple[str, str]]) -> dict:
        counts = defaultdict(int)
        for speaker, text in messages:
            normalized = re.sub(r"\s+", "", text)
            if len(normalized) > 3 and normalized not in _ACKNOWLEDGEMENTS:
                counts[speaker] += 1
        return {
            speaker: {"valid_count": counts[speaker]}
            for speaker in {speaker for speaker, _ in messages}
        }
