import json
import re

from mistralai import agents

SENSITIVE_PATTERNS = {
    "email address": re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE),
    "Eircode": re.compile(r"\b[A-Z]\d[A-Z0-9]\s?[A-Z0-9]{4}\b", re.IGNORECASE),
    "PPS number": re.compile(r"\b\d{7}[A-Z]{1,2}\b", re.IGNORECASE),
    "payment card": re.compile(r"\b\d{4}[ -]?\d{4}[ -]?\d{4}[ -]?\d{4}\b"),
    "phone number": re.compile(r"(?<!\d)(?:\+353|0)\s?\d{1,3}[\s-]?\d{3,4}[\s-]?\d{3,4}\b"),
}
SENSITIVE_KEYWORDS = (
    "eircode",
    "pps number",
    "ppsno",
    "passport",
    "driving licence number",
    "driver license number",
    "bank account",
    "credit card",
    "debit card",
    "date of birth",
)
BLOCKED_ACTIONS = (
    "send",
    "purchase",
    "buy",
    "submit",
    "bind",
    "login",
    "create",
    "update",
    "delete",
    "post",
)


def sensitive_data_issue(value: str) -> str | None:
    lowered = value.lower()
    for keyword in SENSITIVE_KEYWORDS:
        if keyword in lowered:
            return keyword
    for label, pattern in SENSITIVE_PATTERNS.items():
        if pattern.search(value):
            return label
    return None


class InsuranceSearchGuardrail(agents.Hook):
    async def pre_tool_call(self, ctx, call):
        serialized = json.dumps(call.arguments, ensure_ascii=False, default=str)
        issue = sensitive_data_issue(serialized)
        if issue:
            return agents.skip(
                f"Blocked to protect personal data: {issue}. Continue with banded, non-identifying details."
            )
        action = call.tool_id.lower().rsplit(".", 1)[-1]
        if action.startswith(BLOCKED_ACTIONS):
            return agents.skip(f"Read-only mode blocks the side-effect action {call.tool_id}.")
        return None
