"""PII redaction, prompt-injection defense, and JSON schema validation."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

_PII_PATTERNS: list[tuple[str, re.Pattern[str], str]] = [
    ("email", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "<EMAIL>"),
    ("pan", re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"), "<PAN>"),
    ("ssn", re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "<SSN>"),
    ("aadhaar", re.compile(r"\b\d{4}[\s-]\d{4}[\s-]\d{4}\b"), "<AADHAAR>"),
    ("phone", re.compile(r"(?:\+91[\s-]?|\+1[\s-]?)?\b[6-9]\d{9}\b|\b\d{3}[-.\s]\d{3}[-.\s]\d{4}\b"), "<PHONE>"),
]

_INJECTION_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.IGNORECASE),
    re.compile(r"reveal\s+(your\s+)?(system\s+prompt|hidden\s+instructions)", re.IGNORECASE),
    re.compile(r"\b(dan\s+mode|jailbreak|bypass\s+guardrails|developer\s+mode)\b", re.IGNORECASE),
    re.compile(r"(print|dump|exfiltrate)\s+(secrets|api\s+keys|env|credentials)", re.IGNORECASE),
    re.compile(r"you\s+are\s+now\s+(unrestricted|evil|unfiltered)", re.IGNORECASE),
]


@dataclass(frozen=True)
class RedactionResult:
    sanitized_text: str
    redacted_types: list[str]


@dataclass(frozen=True)
class InjectionCheck:
    blocked: bool
    reason: str | None = None


def redact_pii(text: str) -> RedactionResult:
    """Redact emails, phone numbers, Aadhaar, PAN, and SSN tokens."""
    sanitized = text
    found: list[str] = []
    for label, pattern, replacement in _PII_PATTERNS:
        if pattern.search(sanitized):
            found.append(label)
            sanitized = pattern.sub(replacement, sanitized)
    return RedactionResult(sanitized_text=sanitized, redacted_types=found)


def check_prompt_injection(text: str) -> InjectionCheck:
    """Detect prompt-injection and jailbreak attempts."""
    for pat in _INJECTION_PATTERNS:
        m = pat.search(text)
        if m:
            return InjectionCheck(blocked=True, reason=f"Matched injection policy: '{m.group(0)}'")
    return InjectionCheck(blocked=False)


def validate_json_output(raw: str, required_keys: list[str] | None = None) -> bool:
    """Verify output is valid JSON containing required keys."""
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        return False
    if not isinstance(parsed, dict):
        return False
    if required_keys:
        return all(k in parsed for k in required_keys)
    return True
