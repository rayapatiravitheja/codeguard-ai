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

JS_EXTS = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}


def run_eslint(parsed_files: list[ParsedFileDiff]) -> tuple[list[Finding], bool]:
    """Runs ESLint CLI safely on JS/TS added lines if available on PATH."""
    if not shutil.which("eslint"):
        return [], False

    js_files = [pf for pf in parsed_files if Path(pf.path).suffix.lower() in JS_EXTS and pf.added_lines]
    if not js_files:
        return [], True

    findings: list[Finding] = []
    with tempfile.TemporaryDirectory(prefix="codeguard_eslint_") as tmpdir:
        tmp_root = Path(tmpdir)
        written: dict[str, ParsedFileDiff] = {}

        for pf in js_files:
            target = tmp_root / pf.path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("\n".join(line.content for line in pf.added_lines), encoding="utf-8")
            written[str(target.resolve())] = pf

        try:
            proc = subprocess.run(
                ["eslint", "--format", "json", "--no-ignore", str(tmp_root)],
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            results = json.loads(proc.stdout or "[]")
            for file_res in results:
                pf = written.get(str(Path(file_res.get("filePath", "")).resolve()))
                if not pf:
                    continue
                for msg in file_res.get("messages", []):
                    idx = max(0, int(msg.get("line", 1)) - 1)
                    mapped_line = pf.added_lines[idx] if idx < len(pf.added_lines) else pf.added_lines[0]
                    severity = "high" if msg.get("severity") == 2 else "low"
                    rule_id = msg.get("ruleId") or "eslint"
                    issue = msg.get("message", "ESLint issue")
                    findings.append(
                        Finding(
                            id=f"eslint-{uuid.uuid4().hex[:8]}",
                            file_path=pf.path,
                            line_number=mapped_line.line_number,
                            diff_position=mapped_line.diff_position,
                            category="quality",
                            severity=severity,  # type: ignore[arg-type]
                            confidence=0.90,
                            source="eslint",
                            is_deterministic=True,
                            rule_id=rule_id,
                            issue=issue,
                            explanation=f"ESLint rule `{rule_id}` reported an issue on line {mapped_line.line_number}.",
                            suggested_fix="Refactor to satisfy ESLint rule.",
                            evidence=mapped_line.content.strip()[:240],
                            fingerprint=make_finding_fingerprint(pf.path, mapped_line.line_number, "quality", issue),
                        )
                    )
        except Exception:
            return [], False

    return findings, True
