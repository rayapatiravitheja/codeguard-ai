-- =============================================================================
-- CodeGuard AI — Row Level Security (RLS) Policies
-- Ensures strict multi-tenant organization isolation on every user-facing table.
-- =============================================================================

-- Membership helper functions (SECURITY DEFINER avoids recursive RLS evaluation)
CREATE OR REPLACE FUNCTION public.is_org_member(target_org_id UUID)
RETURNS BOOLEAN
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
  SELECT EXISTS (
    SELECT 1
    FROM public.organization_members
    WHERE organization_id = target_org_id
      AND user_id = auth.uid()
  );
$$;

CREATE OR REPLACE FUNCTION public.has_org_role(target_org_id UUID, allowed_roles TEXT[])
RETURNS BOOLEAN
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
  SELECT EXISTS (
    SELECT 1
    FROM public.organization_members
    WHERE organization_id = target_org_id
      AND user_id = auth.uid()
      AND role = ANY(allowed_roles)
  );
$$;

-- Enable RLS on all 13 tables
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.organizations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.organization_members ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.github_installations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.repositories ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.pull_requests ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.review_jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.reviews ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.review_findings ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.review_comments ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.review_rules ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.audit_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.usage_records ENABLE ROW LEVEL SECURITY;

-- 1. profiles
CREATE POLICY profiles_select_own ON public.profiles
  FOR SELECT USING (auth.uid() = id);
CREATE POLICY profiles_update_own ON public.profiles
  FOR UPDATE USING (auth.uid() = id) WITH CHECK (auth.uid() = id);

-- 2. organizations
CREATE POLICY orgs_select_member ON public.organizations
  FOR SELECT USING (public.is_org_member(id));
CREATE POLICY orgs_insert_authenticated ON public.organizations
  FOR INSERT WITH CHECK (auth.uid() IS NOT NULL AND created_by = auth.uid());
CREATE POLICY orgs_update_admin ON public.organizations
  FOR UPDATE USING (public.has_org_role(id, ARRAY['owner', 'admin']));

-- 3. organization_members
CREATE POLICY org_members_select ON public.organization_members
  FOR SELECT USING (public.is_org_member(organization_id));
CREATE POLICY org_members_manage_admin ON public.organization_members
  FOR ALL USING (public.has_org_role(organization_id, ARRAY['owner', 'admin']));

-- 4. github_installations (credentials stay restricted to backend service role)
CREATE POLICY installations_select_member ON public.github_installations
  FOR SELECT USING (public.is_org_member(organization_id));
CREATE POLICY installations_manage_admin ON public.github_installations
  FOR ALL USING (public.has_org_role(organization_id, ARRAY['owner', 'admin']));

-- 5. repositories
CREATE POLICY repos_select_member ON public.repositories
  FOR SELECT USING (public.is_org_member(organization_id));
CREATE POLICY repos_manage_admin ON public.repositories
  FOR ALL USING (public.has_org_role(organization_id, ARRAY['owner', 'admin']));

-- 6. pull_requests
CREATE POLICY prs_select_member ON public.pull_requests
  FOR SELECT USING (
    EXISTS (
      SELECT 1 FROM public.repositories r
      WHERE r.id = pull_requests.repository_id
        AND public.is_org_member(r.organization_id)
    )
  );

-- 7. review_jobs
CREATE POLICY jobs_select_member ON public.review_jobs
  FOR SELECT USING (public.is_org_member(organization_id));

-- 8. reviews
CREATE POLICY reviews_select_member ON public.reviews
  FOR SELECT USING (public.is_org_member(organization_id));

-- 9. review_findings
CREATE POLICY findings_select_member ON public.review_findings
  FOR SELECT USING (public.is_org_member(organization_id));
CREATE POLICY findings_update_reviewer ON public.review_findings
  FOR UPDATE USING (public.has_org_role(organization_id, ARRAY['owner', 'admin', 'reviewer', 'developer']));

-- 10. review_comments
CREATE POLICY comments_select_member ON public.review_comments
  FOR SELECT USING (public.is_org_member(organization_id));

-- 11. review_rules
CREATE POLICY rules_select_member ON public.review_rules
  FOR SELECT USING (public.is_org_member(organization_id));
CREATE POLICY rules_manage_admin ON public.review_rules
  FOR ALL USING (public.has_org_role(organization_id, ARRAY['owner', 'admin', 'reviewer']));

-- 12. audit_logs (read-only for org admins/owners; inserts happen via backend service role)
CREATE POLICY audit_logs_select_admin ON public.audit_logs
  FOR SELECT USING (public.has_org_role(organization_id, ARRAY['owner', 'admin']));

-- 13. usage_records
CREATE POLICY usage_records_select_member ON public.usage_records
  FOR SELECT USING (public.is_org_member(organization_id));

-- Explicit schema & table privileges (required for PostgREST / service_role access)
GRANT USAGE ON SCHEMA public TO anon, authenticated, service_role;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO service_role;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO service_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO authenticated;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO authenticated;
