from __future__ import annotations

import re
import uuid

from app.models.schemas import Finding
from app.services.diff_analyzer import ParsedFileDiff
from app.services.security_guards import make_finding_fingerprint

SECRET_PATTERNS = [
    ("aws-access-key", "AWS Access Key ID", re.compile(r"\b(AKIA[0-9A-Z]{16})\b"), "CWE-798"),
    ("github-pat", "GitHub Personal Access Token", re.compile(r"\b(ghp_[a-zA-Z0-9]{36}|github_pat_[a-zA-Z0-9_]{22,})\b"), "CWE-798"),
    ("groq-api-key", "Groq API Key", re.compile(r"\b(gsk_[a-zA-Z0-9]{20,})\b"), "CWE-798"),
    ("stripe-secret", "Stripe Secret Key", re.compile(r"\b(sk_(live|test)_[0-9a-zA-Z]{16,})\b"), "CWE-798"),
    ("private-key", "Private Cryptographic Key", re.compile(r"-----BEGIN (RSA|EC|OPENSSH|DSA|PRIVATE) KEY-----"), "CWE-321"),
    (
        "hardcoded-credential",
        "Hardcoded Secret / Password Assignment",
        re.compile(r"(api_?key|secret|password|auth_?token)\s*[:=]\s*['\"][A-Za-z0-9_\-\/+=]{8,}['\"]", re.I),
        "CWE-798",
    ),
]

SECURITY_PATTERNS = [
    (
        "sql-injection",
        "Potential SQL Injection",
        re.compile(r"(SELECT|INSERT|UPDATE|DELETE)\b.*(\$\{|\+\s*\w|f['\"])", re.I),
        "critical",
        "CWE-89",
        "Use parameterized queries / prepared statements instead of string interpolation.",
    ),
    (
        "xss-dangerous-html",
        "Cross-Site Scripting (XSS) via dangerouslySetInnerHTML / innerHTML",
        re.compile(r"(dangerouslySetInnerHTML|\.innerHTML\s*=)"),
        "critical",
        "CWE-79",
        "Sanitize untrusted HTML with DOMPurify before rendering, or render plain text.",
    ),
    (
        "eval-injection",
        "Dynamic Code Execution via eval() / exec()",
        re.compile(r"\b(eval|exec)\s*\("),
        "critical",
        "CWE-95",
        "Avoid eval/exec; use safe parsers such as JSON.parse / json.loads or explicit dispatch tables.",
    ),
    (
        "subprocess-shell",
        "OS Command Injection via shell=True",
        re.compile(r"subprocess\.(call|run|Popen)\s*\(.*shell\s*=\s*True", re.I),
        "critical",
        "CWE-78",
        "Set shell=False and pass command arguments as a list.",
    ),
    (
        "jwt-decode-unverified",
        "Unverified JWT Decode",
        re.compile(r"jwt\.decode\s*\("),
        "high",
        "CWE-347",
        "Verify JWT signatures using jwt.verify() (or PyJWT with verify_signature=True).",
    ),
]


def scan_secrets_and_patterns(parsed_files: list[ParsedFileDiff]) -> list[Finding]:
    """Deterministic zero-dependency scanner for secrets and high-risk OWASP patterns."""
    findings: list[Finding] = []

    for pf in parsed_files:
        for line in pf.added_lines:
            code = line.content.strip()
            if not code or code.startswith(("//", "#", "/*", "*")):
                continue

            for rule_id, title, pattern, cwe in SECRET_PATTERNS:
                if "env" in code.lower() and rule_id == "hardcoded-credential":
                    continue
                if pattern.search(code):
                    fp = make_finding_fingerprint(pf.path, line.line_number, "security", title)
                    findings.append(
                        Finding(
                            id=f"sec-{uuid.uuid4().hex[:8]}",
                            file_path=pf.path,
                            line_number=line.line_number,
                            diff_position=line.diff_position,
                            category="security",
                            severity="critical",
                            confidence=0.98,
                            source="secret_scanner",
                            is_deterministic=True,
                            rule_id=rule_id,
                            cwe=cwe,
                            issue=title,
                            explanation=f"Detected {title.lower()} in added code line {line.line_number}.",
                            suggested_fix="Remove the hardcoded value from source control, rotate the credential immediately, and load it from environment variables.",
                            evidence=code[:240],
                            fingerprint=fp,
                        )
                    )
                    break

            for rule_id, title, pattern, severity, cwe, fix in SECURITY_PATTERNS:
                if "dompurify" in code.lower() and rule_id == "xss-dangerous-html":
                    continue
                if pattern.search(code):
                    fp = make_finding_fingerprint(pf.path, line.line_number, "security", title)
                    findings.append(
                        Finding(
                            id=f"pat-{uuid.uuid4().hex[:8]}",
                            file_path=pf.path,
                            line_number=line.line_number,
                            diff_position=line.diff_position,
                            category="security",
                            severity=severity,  # type: ignore[arg-type]
                            confidence=0.95,
                            source="secret_scanner",
                            is_deterministic=True,
                            rule_id=rule_id,
                            cwe=cwe,
                            issue=title,
                            explanation=f"Matched deterministic security rule `{rule_id}` ({cwe}).",
                            suggested_fix=fix,
                            evidence=code[:240],
                            fingerprint=fp,
                        )
                    )

    return findings
