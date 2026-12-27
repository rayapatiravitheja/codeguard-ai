from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field

Severity = Literal["critical", "high", "medium", "low", "info"]
Category = Literal["security", "bug", "performance", "quality", "dependency"]
FindingSource = Literal[
    "semgrep",
    "eslint",
    "secret_scanner",
    "bug_agent",
    "security_agent",
    "performance_agent",
    "quality_agent",
]
Recommendation = Literal["approve", "request_changes", "comment"]
GateStatus = Literal["pass", "fail", "neutral"]


class DiffFileInput(BaseModel):
    path: str
    status: Literal["added", "modified", "deleted", "renamed"] = "modified"
    patch: str = ""


class GateConfig(BaseModel):
    min_overall_score: int = Field(default=75, ge=0, le=100)
    block_on_critical_deterministic: bool = True
    block_on_secrets: bool = True
    block_on_ai_only: bool = False
    max_high_issues: int = Field(default=3, ge=0)
    ai_provider: Literal["ollama", "groq"] | None = None


class Finding(BaseModel):
    id: str
    file_path: str
    line_number: int = Field(ge=1)
    diff_position: int | None = None
    category: Category
    severity: Severity
    confidence: float = Field(ge=0.0, le=1.0)
    source: FindingSource
    is_deterministic: bool = False
    rule_id: str | None = None
    cwe: str | None = None
    issue: str
    explanation: str
    suggested_fix: str | None = None
    evidence: str
    fingerprint: str
    status: Literal["open", "accepted", "dismissed", "fixed"] = "open"


class ScoreBreakdown(BaseModel):
    overall: int = Field(ge=0, le=100)
    security: int = Field(ge=0, le=100)
    code_quality: int = Field(ge=0, le=100)
    maintainability: int = Field(ge=0, le=100)
    performance: int = Field(ge=0, le=100)
    reliability: int = Field(ge=0, le=100)


class ReviewRequest(BaseModel):
    repo_full_name: str = "demo/repository"
    pr_number: int = 1
    pr_title: str = "Pull Request"
    pr_description: str = ""
    head_sha: str = "local-head"
    files: list[DiffFileInput] = Field(min_length=1)
    ai_provider: Literal["ollama", "groq"] | None = None
    gate_config: GateConfig | None = None


class ReviewReport(BaseModel):
    id: str
    repo_full_name: str
    pr_number: int
    pr_title: str
    head_sha: str
    ai_provider: str
    ai_model: str
    scores: ScoreBreakdown
    recommendation: Recommendation
    gate_status: GateStatus
    gate_reasons: list[str] = Field(default_factory=list)
    summary: str
    findings: list[Finding] = Field(default_factory=list)
    analyzers_run: list[str] = Field(default_factory=list)
    prompt_tokens: int = 0
    completion_tokens: int = 0
    estimated_cost_usd: float = 0.0
    latency_ms: int = 0
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
