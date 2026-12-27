export type Severity = 'critical' | 'high' | 'medium' | 'low' | 'info';
export type Category = 'security' | 'bug' | 'performance' | 'quality' | 'dependency';
export type AIProviderType = 'ollama' | 'groq';

export interface Finding {
  id: string;
  file_path: string;
  line_number: number;
  diff_position?: number | null;
  category: Category;
  severity: Severity;
  confidence: number;
  source: string;
  is_deterministic: boolean;
  rule_id?: string | null;
  cwe?: string | null;
  issue: string;
  explanation: string;
  suggested_fix?: string | null;
  evidence: string;
  fingerprint: string;
  status: 'open' | 'accepted' | 'dismissed' | 'fixed';
}

export interface ScoreBreakdown {
  overall: number;
  security: number;
  code_quality: number;
  maintainability: number;
  performance: number;
  reliability: number;
}

export interface GateConfig {
  min_overall_score: number;
  block_on_critical_deterministic: boolean;
  block_on_secrets: boolean;
  block_on_ai_only: boolean;
  max_high_issues: number;
  ai_provider?: AIProviderType;
}

export interface ReviewReport {
  id: string;
  repo_full_name: string;
  pr_number: number;
  pr_title: string;
  head_sha: string;
  ai_provider: string;
  ai_model: string;
  scores: ScoreBreakdown;
  recommendation: 'approve' | 'request_changes' | 'comment';
  gate_status: 'pass' | 'fail' | 'neutral';
  gate_reasons: string[];
  summary: string;
  findings: Finding[];
  analyzers_run: string[];
  prompt_tokens: number;
  completion_tokens: number;
  estimated_cost_usd: number;
  latency_ms: number;
  created_at: string;
}

export interface HealthStatus {
  status: string;
  service: string;
  ai_provider: string;
  ai_model: string;
  analyzers: {
    secret_scanner: boolean;
    semgrep: boolean;
    eslint: boolean;
  };
  supabase_configured: boolean;
}

export interface AnalyticsSummary {
  total_reviews: number;
  total_findings: number;
  avg_overall_score: number;
  avg_security_score: number;
  total_cost_usd: number;
  total_tokens?: number;
  avg_latency_ms?: number;
  severity_counts: Record<Severity, number>;
  category_counts: Record<string, number>;
  recent_scores: Array<{ pr: string; overall: number; security: number; findings: number }>;
}

export interface AuditLogEntry {
  id: string;
  action: string;
  actor_label: string;
  resource_type: string;
  resource_id?: string;
  metadata?: Record<string, unknown>;
  created_at?: string;
}
