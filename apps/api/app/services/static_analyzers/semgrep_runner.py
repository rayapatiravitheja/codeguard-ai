from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import uuid
from pathlib import Path

from app.models.schemas import Finding
from app.services.diff_analyzer import ParsedFileDiff
from app.services.security_guards import make_finding_fingerprint


def run_semgrep(parsed_files: list[ParsedFileDiff]) -> tuple[list[Finding], bool]:
    """Runs Semgrep CLI safely with JSON output if installed on PATH."""
    if not shutil.which("semgrep"):
        return [], False

    findings: list[Finding] = []
    with tempfile.TemporaryDirectory(prefix="codeguard_semgrep_") as tmpdir:
        tmp_root = Path(tmpdir)
        written_files: dict[str, ParsedFileDiff] = {}

        for pf in parsed_files:
            if not pf.added_lines:
                continue
            target = tmp_root / pf.path
            target.parent.mkdir(parents=True, exist_ok=True)
            content = "\n".join(line.content for line in pf.added_lines)
            target.write_text(content, encoding="utf-8")
            written_files[str(target.resolve())] = pf

        if not written_files:
            return [], True

        try:
            proc = subprocess.run(
                ["semgrep", "--config", "auto", "--json", "--quiet", str(tmp_root)],
                capture_output=True,
                text=True,
                timeout=45,
                check=False,
            )
            data = json.loads(proc.stdout or "{}")
            for result in data.get("results", []):
                res_path = str(Path(result.get("path", "")).resolve())
                pf = written_files.get(res_path)
                if not pf:
                    continue
                idx = max(0, int(result.get("start", {}).get("line", 1)) - 1)
                mapped_line = pf.added_lines[idx] if idx < len(pf.added_lines) else pf.added_lines[0]
                sev_raw = str(result.get("extra", {}).get("severity", "WARNING")).upper()
                severity = "critical" if sev_raw == "ERROR" else "high" if sev_raw == "WARNING" else "medium"
                issue = result.get("check_id", "Semgrep finding")
                findings.append(
                    Finding(
                        id=f"semgrep-{uuid.uuid4().hex[:8]}",
                        file_path=pf.path,
                        line_number=mapped_line.line_number,
                        diff_position=mapped_line.diff_position,
                        category="security",
                        severity=severity,  # type: ignore[arg-type]
                        confidence=0.92,
                        source="semgrep",
                        is_deterministic=True,
                        rule_id=issue,
                        issue=issue,
                        explanation=result.get("extra", {}).get("message", "Semgrep static analysis rule triggered."),
                        suggested_fix=result.get("extra", {}).get("fix"),
                        evidence=mapped_line.content.strip()[:240],
                        fingerprint=make_finding_fingerprint(pf.path, mapped_line.line_number, "security", issue),
                    )
                )
        except Exception:
            return [], False

    return findings, True
