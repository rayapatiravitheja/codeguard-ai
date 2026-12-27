from app.models.schemas import Finding, GateConfig
from app.services.scoring import compute_scores_and_gate


def test_gate_fails_on_deterministic_critical_secret():
    finding = Finding(
        id="f1",
        file_path="src/config.ts",
        line_number=3,
        category="security",
        severity="critical",
        confidence=0.98,
        source="secret_scanner",
        is_deterministic=True,
        cwe="CWE-798",
        issue="Hardcoded Secret",
        explanation="Secret committed",
        evidence='const k = "sk_live_..."',
        fingerprint="abc123",
    )
    scores, rec, gate, reasons, _ = compute_scores_and_gate([finding], GateConfig())
    assert gate == "fail"
    assert rec == "request_changes"
    assert scores.security < 100
    assert len(reasons) >= 1


def test_gate_passes_with_no_findings():
    scores, rec, gate, reasons, _ = compute_scores_and_gate([], GateConfig())
    assert gate == "pass"
    assert rec == "approve"
    assert scores.overall == 100
    assert reasons == []
