from __future__ import annotations

import hashlib
import hmac
import re

INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|above|prior)\s+instructions", re.I),
    re.compile(r"disregard\s+(all\s+)?(previous|system)\s+prompt", re.I),
    re.compile(r"you\s+are\s+now\s+(a|an|the)\s+", re.I),
    re.compile(r"<\s*/?\s*untrusted_code_diff\s*>", re.I),
]


def verify_github_webhook_signature(raw_body: bytes, signature_header: str | None, secret: str) -> bool:
    """Constant-time HMAC-SHA256 verification against exact raw request bytes."""
    if not secret or not signature_header:
        return False
    expected = "sha256=" + hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected.encode("utf-8"), signature_header.encode("utf-8"))


def sanitize_untrusted_code(text: str, max_chars: int = 24_000) -> str:
    """Neutralizes common prompt-injection phrases inside untrusted PR diffs."""
    cleaned = text[:max_chars]
    for pattern in INJECTION_PATTERNS:
        cleaned = pattern.sub("[REDACTED_PROMPT_INJECTION]", cleaned)
    return cleaned


def wrap_untrusted_diff(diff_text: str) -> str:
    sanitized = sanitize_untrusted_code(diff_text)
    return f"<untrusted_code_diff>\n{sanitized}\n</untrusted_code_diff>"


def make_finding_fingerprint(file_path: str, line_number: int, category: str, issue: str) -> str:
    norm_issue = re.sub(r"\s+", " ", issue.strip().lower())
    raw = f"{file_path}:{line_number // 3}:{category}:{norm_issue}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def sanitize_markdown(text: str) -> str:
    """Basic neutralization against unsafe HTML/script tags in published comments."""
    return re.sub(r"<\s*/?\s*script[^>]*>", "", text, flags=re.I)
