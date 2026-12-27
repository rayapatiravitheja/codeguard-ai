-- =============================================================================
-- CodeGuard AI — Complete Initial Schema (Supabase / PostgreSQL 15+)
-- =============================================================================

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Helper trigger for updated_at timestamps
CREATE OR REPLACE FUNCTION public.set_updated_at()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
  NEW.updated_at = NOW();
  RETURN NEW;
END;
$$;

-- 1. profiles (linked 1:1 with auth.users)
CREATE TABLE IF NOT EXISTS public.profiles (
  id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  email TEXT UNIQUE,
  full_name TEXT,
  avatar_url TEXT,
  github_user_id BIGINT UNIQUE,
  github_username TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TRIGGER trg_profiles_updated_at
  BEFORE UPDATE ON public.profiles
  FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- Auto-create profile row on Supabase Auth signup
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
BEGIN
  INSERT INTO public.profiles (id, email, full_name, avatar_url)
  VALUES (
    NEW.id,
    NEW.email,
    COALESCE(NEW.raw_user_meta_data ->> 'full_name', NEW.raw_user_meta_data ->> 'name'),
    NEW.raw_user_meta_data ->> 'avatar_url'
  )
  ON CONFLICT (id) DO NOTHING;
  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
  AFTER INSERT ON auth.users
  FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();

-- 2. organizations
CREATE TABLE IF NOT EXISTS public.organizations (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name TEXT NOT NULL,
  slug TEXT NOT NULL UNIQUE,
  plan TEXT NOT NULL DEFAULT 'free' CHECK (plan IN ('free', 'pro', 'enterprise')),
  monthly_ai_budget_usd NUMERIC(10, 2) NOT NULL DEFAULT 25.00,
  created_by UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TRIGGER trg_organizations_updated_at
  BEFORE UPDATE ON public.organizations
  FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 3. organization_members
CREATE TABLE IF NOT EXISTS public.organization_members (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  role TEXT NOT NULL DEFAULT 'developer' CHECK (role IN ('owner', 'admin', 'reviewer', 'developer', 'viewer')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (organization_id, user_id)
);

CREATE INDEX IF NOT EXISTS idx_org_members_user ON public.organization_members(user_id);
CREATE INDEX IF NOT EXISTS idx_org_members_org ON public.organization_members(organization_id);

-- 4. github_installations
CREATE TABLE IF NOT EXISTS public.github_installations (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
  github_installation_id BIGINT NOT NULL UNIQUE,
  account_login TEXT NOT NULL,
  account_type TEXT NOT NULL CHECK (account_type IN ('User', 'Organization')),
  status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'suspended', 'deleted')),
  permissions JSONB NOT NULL DEFAULT '{}'::jsonb,
  encrypted_credentials TEXT,
  installed_by UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TRIGGER trg_github_installations_updated_at
  BEFORE UPDATE ON public.github_installations
  FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 5. repositories
CREATE TABLE IF NOT EXISTS public.repositories (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
  installation_id UUID REFERENCES public.github_installations(id) ON DELETE SET NULL,
  github_repo_id BIGINT UNIQUE,
  full_name TEXT NOT NULL UNIQUE,
  default_branch TEXT NOT NULL DEFAULT 'main',
  is_private BOOLEAN NOT NULL DEFAULT TRUE,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  language TEXT,
  gate_config JSONB NOT NULL DEFAULT '{
    "min_overall_score": 75,
    "block_on_critical_deterministic": true,
    "block_on_secrets": true,
    "block_on_ai_only": false,
    "max_high_issues": 3,
    "ai_provider": "ollama"
  }'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_repositories_org ON public.repositories(organization_id);

CREATE TRIGGER trg_repositories_updated_at
  BEFORE UPDATE ON public.repositories
  FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 6. pull_requests
CREATE TABLE IF NOT EXISTS public.pull_requests (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  repository_id UUID NOT NULL REFERENCES public.repositories(id) ON DELETE CASCADE,
  github_pr_number INT NOT NULL,
  title TEXT NOT NULL,
  description TEXT,
  author_login TEXT NOT NULL,
  base_repo_full_name TEXT NOT NULL,
  head_repo_full_name TEXT NOT NULL,
  is_fork BOOLEAN NOT NULL DEFAULT FALSE,
  base_branch TEXT NOT NULL DEFAULT 'main',
  head_branch TEXT NOT NULL,
  head_sha TEXT NOT NULL,
  state TEXT NOT NULL DEFAULT 'open' CHECK (state IN ('open', 'closed', 'merged')),
  html_url TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (repository_id, github_pr_number)
);

CREATE INDEX IF NOT EXISTS idx_pull_requests_repo ON public.pull_requests(repository_id);
CREATE INDEX IF NOT EXISTS idx_pull_requests_head_sha ON public.pull_requests(head_sha);

CREATE TRIGGER trg_pull_requests_updated_at
  BEFORE UPDATE ON public.pull_requests
  FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 7. review_jobs (webhook idempotency + queue tracking)
CREATE TABLE IF NOT EXISTS public.review_jobs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
  repository_id UUID NOT NULL REFERENCES public.repositories(id) ON DELETE CASCADE,
  pull_request_id UUID REFERENCES public.pull_requests(id) ON DELETE CASCADE,
  delivery_id TEXT NOT NULL UNIQUE,
  event_type TEXT NOT NULL,
  action TEXT,
  head_sha TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'queued' CHECK (status IN ('queued', 'processing', 'completed', 'failed', 'skipped')),
  attempts INT NOT NULL DEFAULT 0,
  error_message TEXT,
  queued_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  started_at TIMESTAMPTZ,
  completed_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_review_jobs_status ON public.review_jobs(status);
CREATE INDEX IF NOT EXISTS idx_review_jobs_org ON public.review_jobs(organization_id);

-- 8. reviews
CREATE TABLE IF NOT EXISTS public.reviews (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
  repository_id UUID NOT NULL REFERENCES public.repositories(id) ON DELETE CASCADE,
  pull_request_id UUID REFERENCES public.pull_requests(id) ON DELETE CASCADE,
  review_job_id UUID REFERENCES public.review_jobs(id) ON DELETE SET NULL,
  head_sha TEXT NOT NULL,
  pr_title TEXT NOT NULL,
  ai_provider TEXT NOT NULL,
  ai_model TEXT NOT NULL,
  overall_score INT NOT NULL CHECK (overall_score BETWEEN 0 AND 100),
  security_score INT NOT NULL CHECK (security_score BETWEEN 0 AND 100),
  code_quality_score INT NOT NULL CHECK (code_quality_score BETWEEN 0 AND 100),
  maintainability_score INT NOT NULL CHECK (maintainability_score BETWEEN 0 AND 100),
  performance_score INT NOT NULL CHECK (performance_score BETWEEN 0 AND 100),
  reliability_score INT NOT NULL CHECK (reliability_score BETWEEN 0 AND 100),
  recommendation TEXT NOT NULL CHECK (recommendation IN ('approve', 'request_changes', 'comment')),
  gate_status TEXT NOT NULL CHECK (gate_status IN ('pass', 'fail', 'neutral')),
  gate_reasons JSONB NOT NULL DEFAULT '[]'::jsonb,
  summary TEXT NOT NULL,
  findings_count INT NOT NULL DEFAULT 0,
  critical_count INT NOT NULL DEFAULT 0,
  high_count INT NOT NULL DEFAULT 0,
  medium_count INT NOT NULL DEFAULT 0,
  low_count INT NOT NULL DEFAULT 0,
  info_count INT NOT NULL DEFAULT 0,
  github_check_run_id BIGINT,
  latency_ms INT NOT NULL DEFAULT 0,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (repository_id, head_sha)
);

CREATE INDEX IF NOT EXISTS idx_reviews_repo_created ON public.reviews(repository_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_reviews_org_created ON public.reviews(organization_id, created_at DESC);

-- 9. review_findings
CREATE TABLE IF NOT EXISTS public.review_findings (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
  review_id UUID NOT NULL REFERENCES public.reviews(id) ON DELETE CASCADE,
  file_path TEXT NOT NULL,
  line_number INT NOT NULL CHECK (line_number >= 1),
  diff_position INT,
  category TEXT NOT NULL CHECK (category IN ('security', 'bug', 'performance', 'quality', 'dependency')),
  severity TEXT NOT NULL CHECK (severity IN ('critical', 'high', 'medium', 'low', 'info')),
  confidence NUMERIC(3, 2) NOT NULL CHECK (confidence BETWEEN 0 AND 1),
  source TEXT NOT NULL CHECK (source IN ('semgrep', 'eslint', 'secret_scanner', 'bug_agent', 'security_agent', 'performance_agent', 'quality_agent')),
  is_deterministic BOOLEAN NOT NULL DEFAULT FALSE,
  rule_id TEXT,
  cwe TEXT,
  issue TEXT NOT NULL,
  explanation TEXT NOT NULL,
  suggested_fix TEXT,
  evidence TEXT NOT NULL,
  fingerprint TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'accepted', 'dismissed', 'fixed')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_findings_review ON public.review_findings(review_id);
CREATE INDEX IF NOT EXISTS idx_findings_org_severity ON public.review_findings(organization_id, severity);
CREATE INDEX IF NOT EXISTS idx_findings_fingerprint ON public.review_findings(fingerprint);

-- 10. review_comments (published GitHub comments for deduplication)
CREATE TABLE IF NOT EXISTS public.review_comments (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
  review_id UUID NOT NULL REFERENCES public.reviews(id) ON DELETE CASCADE,
  finding_id UUID REFERENCES public.review_findings(id) ON DELETE SET NULL,
  github_comment_id BIGINT,
  comment_type TEXT NOT NULL CHECK (comment_type IN ('summary', 'inline')),
  file_path TEXT,
  line_number INT,
  body TEXT NOT NULL,
  published_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (review_id, comment_type, file_path, line_number)
);

-- 11. review_rules (custom org/repo rules & suppressions)
CREATE TABLE IF NOT EXISTS public.review_rules (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
  repository_id UUID REFERENCES public.repositories(id) ON DELETE CASCADE,
  name TEXT NOT NULL,
  rule_type TEXT NOT NULL CHECK (rule_type IN ('enforce', 'suppress', 'threshold')),
  category TEXT,
  pattern TEXT,
  severity TEXT CHECK (severity IN ('critical', 'high', 'medium', 'low', 'info')),
  description TEXT,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_by UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TRIGGER trg_review_rules_updated_at
  BEFORE UPDATE ON public.review_rules
  FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 12. audit_logs
CREATE TABLE IF NOT EXISTS public.audit_logs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
  actor_id UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
  actor_label TEXT NOT NULL,
  action TEXT NOT NULL,
  resource_type TEXT NOT NULL,
  resource_id TEXT,
  metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
  ip_address TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_audit_logs_org_created ON public.audit_logs(organization_id, created_at DESC);

-- 13. usage_records (AI token & cost tracking)
CREATE TABLE IF NOT EXISTS public.usage_records (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
  repository_id UUID REFERENCES public.repositories(id) ON DELETE SET NULL,
  review_id UUID REFERENCES public.reviews(id) ON DELETE SET NULL,
  ai_provider TEXT NOT NULL,
  ai_model TEXT NOT NULL,
  agent_name TEXT NOT NULL,
  prompt_tokens INT NOT NULL DEFAULT 0,
  completion_tokens INT NOT NULL DEFAULT 0,
  total_tokens INT NOT NULL DEFAULT 0,
  estimated_cost_usd NUMERIC(10, 6) NOT NULL DEFAULT 0,
  latency_ms INT NOT NULL DEFAULT 0,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_usage_records_org_created ON public.usage_records(organization_id, created_at DESC);
