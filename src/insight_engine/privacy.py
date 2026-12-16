"""Lesson 7: privacy guardrail, shared by the MCP server and the agents."""
import re

PHONE = re.compile(r"(?:\+91[\s-]?)?\b[6-9]\d{4}[\s-]?\d{5}\b")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")


def redact(text: str) -> str:
    """Replace phone numbers and emails with placeholders."""
    text = EMAIL.sub("[EMAIL REDACTED]", text)
    return PHONE.sub("[PHONE REDACTED]", text)


def find_pii(text: str) -> list[str]:
    """Return any phone numbers or emails found in the text."""
    return EMAIL.findall(text) + PHONE.findall(text)
