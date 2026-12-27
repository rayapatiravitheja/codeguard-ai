from app.models.schemas import DiffFileInput
from app.services.diff_analyzer import parse_all_diffs
from app.services.static_analyzers.secret_scanner import scan_secrets_and_patterns


def test_detects_hardcoded_secret_and_sql_injection():
    files = parse_all_diffs(
        [
            DiffFileInput(
                path="src/db.ts",
                patch=(
                    'const key = "sk_live_1234567890abcdefghij";\n'
                    'const q = "SELECT * FROM users WHERE id = " + userId;\n'
                ),
            )
        ]
    )
    findings = scan_secrets_and_patterns(files)
    cwes = {f.cwe for f in findings}
    assert "CWE-798" in cwes
    assert "CWE-89" in cwes
    assert all(f.is_deterministic for f in findings)
