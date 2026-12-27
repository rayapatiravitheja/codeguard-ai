import React, { useEffect, useState } from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  ResponsiveContainer,
} from 'recharts';
import {
  Play,
  Github,
  CheckCircle2,
  XCircle,
  Loader2,
  ShieldCheck,
  AlertTriangle,
} from 'lucide-react';
import { Sidebar, NavTab } from './components/Sidebar';
import { ScoreCard } from './components/ScoreCard';
import { FindingCard } from './components/FindingCard';
import { LandingPage } from './components/LandingPage';
import { api, RepositoryItem, TeamMember } from './lib/api';
import { supabase } from './lib/supabase';
import {
  AIProviderType,
  AnalyticsSummary,
  AuditLogEntry,
  GateConfig,
  HealthStatus,
  ReviewReport,
} from './types';

const SAMPLE_PATCH = `@@ -1,5 +1,10 @@
+const stripeKey = "sk_live_99887766554433221100";
+export async function getUser(db: any, userId: string) {
+  const query = "SELECT * FROM users WHERE id = " + userId;
+  const rows = await db.query(query);
+  return eval(rows[0].expression);
+}`;

export default function App() {
  const [githubUser, setGithubUser] = useState<string | null>(() => {
    const params = new URLSearchParams(window.location.search);
    return params.get('github_connected') === '1' ? params.get('github_user') : null;
  });
  const [userEmail, setUserEmail] = useState<string | null>(() => {
    const params = new URLSearchParams(window.location.search);
    return params.get('github_connected') === '1' ? `${params.get('github_user')}@github` : null;
  });
  const [userFullName, setUserFullName] = useState<string>(() => {
    const params = new URLSearchParams(window.location.search);
    return params.get('github_connected') === '1' ? params.get('github_user') || '' : '';
  });
  const [showAuthScreen, setShowAuthScreen] = useState(false);
  const [authMode, setAuthMode] = useState<'signin' | 'signup' | 'forgot'>('signin');
  const [fullNameInput, setFullNameInput] = useState('');
  const [emailInput, setEmailInput] = useState('');
  const [passwordInput, setPasswordInput] = useState('');
  const [confirmPasswordInput, setConfirmPasswordInput] = useState('');
  const [profileSaveMsg, setProfileSaveMsg] = useState<string | null>(null);
  const [authError, setAuthError] = useState<string | null>(null);
  const [authNotice, setAuthNotice] = useState<string | null>(null);

  const [activeTab, setActiveTab] = useState<NavTab>('overview');
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [reviews, setReviews] = useState<ReviewReport[]>([]);
  const [selectedReview, setSelectedReview] = useState<ReviewReport | null>(null);
  const [analytics, setAnalytics] = useState<AnalyticsSummary | null>(null);
  const [auditLogs, setAuditLogs] = useState<AuditLogEntry[]>([]);
  const [repositories, setRepositories] = useState<RepositoryItem[]>([]);
  const [teamMembers, setTeamMembers] = useState<TeamMember[]>([]);
  const [newRepoInput, setNewRepoInput] = useState('');

  // Manual review form
  const [repoName, setRepoName] = useState('acme-org/payments-api');
  const [prNumber, setPrNumber] = useState(42);
  const [prTitle, setPrTitle] = useState('feat: user lookup endpoint');
  const [filePath, setFilePath] = useState('src/routes/users.ts');
  const [patchText, setPatchText] = useState(SAMPLE_PATCH);
  const [aiProvider, setAiProvider] = useState<AIProviderType>('ollama');
  const [gateConfig, setGateConfig] = useState<GateConfig>({
    min_overall_score: 75,
    block_on_critical_deterministic: true,
    block_on_secrets: true,
    block_on_ai_only: false,
    max_high_issues: 3,
    ai_provider: 'ollama',
  });

  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [apiError, setApiError] = useState<string | null>(null);

  const refreshData = async () => {
    try {
      const [h, r, a, l, rp, tm] = await Promise.all([
        api.getHealth(),
        api.getReviews(),
        api.getAnalytics(),
        api.getAuditLogs(),
        api.getRepositories(),
        api.getTeam(),
      ]);
      setHealth(h);
      setReviews(r.reviews);
      if (r.reviews.length > 0 && !selectedReview) setSelectedReview(r.reviews[0]);
      setAnalytics(a);
      setAuditLogs(l.logs);
      setRepositories(rp.repositories);
      setTeamMembers(tm.members);
      setApiError(null);
    } catch {
      setApiError('Backend API (http://localhost:8000) is offline. Start it with uvicorn app.main:app --reload.');
    }
  };

  useEffect(() => {
    refreshData();
  }, []);

  const handleAuthSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setAuthError(null);
    setAuthNotice(null);

    if (authMode === 'forgot') {
      if (supabase) {
        const { error } = await supabase.auth.resetPasswordForEmail(emailInput, {
          redirectTo: window.location.origin,
        });
        if (error) {
          setAuthError(error.message);
          return;
        }
      }
      setAuthNotice(`Password reset link sent to ${emailInput}. Check your inbox.`);
      return;
    }

    if (authMode === 'signup') {
      if (!fullNameInput.trim()) {
        setAuthError('Please enter your full name.');
        return;
      }
      if (passwordInput !== confirmPasswordInput) {
        setAuthError('Passwords do not match.');
        return;
      }
      if (supabase) {
        const { data, error } = await supabase.auth.signUp({
          email: emailInput,
          password: passwordInput,
          options: { data: { full_name: fullNameInput.trim() } },
        });
        if (error) {
          setAuthError(error.message);
          return;
        }
        if (data.session?.user?.email) {
          setUserEmail(data.session.user.email);
          setUserFullName(fullNameInput.trim());
          setShowAuthScreen(false);
        } else {
          setAuthNotice('Account created! Check your email to confirm, then sign in.');
        }
        return;
      }
      setUserEmail(emailInput || 'developer@codeguard.ai');
      setUserFullName(fullNameInput.trim());
      setShowAuthScreen(false);
      return;
    }

    if (supabase) {
      const { data, error } = await supabase.auth.signInWithPassword({
        email: emailInput,
        password: passwordInput,
      });
      if (error) {
        setAuthError(error.message);
        return;
      }
      setUserEmail(data.user?.email || emailInput);
      setUserFullName((data.user?.user_metadata?.full_name as string) || '');
      setShowAuthScreen(false);
    } else {
      setUserEmail(emailInput || 'developer@codeguard.ai');
      setShowAuthScreen(false);
    }
  };

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setProfileSaveMsg(null);
    if (supabase) {
      const { error } = await supabase.auth.updateUser({
        data: { full_name: userFullName.trim() },
      });
      if (error) {
        setProfileSaveMsg(`Error: ${error.message}`);
        return;
      }
    }
    setProfileSaveMsg('Profile updated.');
  };

  const handleRunReview = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsAnalyzing(true);
    setApiError(null);
    try {
      const report = await api.analyzeDiff({
        repo_full_name: repoName,
        pr_number: prNumber,
        pr_title: prTitle,
        files: [{ path: filePath, status: 'modified', patch: patchText }],
        ai_provider: aiProvider,
        gate_config: { ...gateConfig, ai_provider: aiProvider },
      });
      setSelectedReview(report);
      await refreshData();
      setActiveTab('pull_requests');
    } catch (err: any) {
      setApiError(err.message || 'Failed to analyze diff');
    } finally {
      setIsAnalyzing(false);
    }
  };

  const handleConnectGitHub = async () => {
    try {
      const { url } = await api.getGitHubOAuthUrl();
      window.open(url, '_blank', 'noopener,noreferrer');
    } catch (err: any) {
      setApiError(err.message || 'Failed to fetch GitHub OAuth URL');
    }
  };

  if (!userEmail && !showAuthScreen) {
    return (
      <LandingPage
        onConnectGitHub={handleConnectGitHub}
        onOpenAuth={(mode) => {
          setAuthMode(mode);
          setAuthError(null);
          setAuthNotice(null);
          setShowAuthScreen(true);
        }}
        onEnterDemo={() => setUserEmail('local-dev@codeguard.ai')}
      />
    );
  }

  if (!userEmail && showAuthScreen) {
    return (
      <div className="min-h-screen flex items-center justify-center p-4 bg-[#0b0f17]">
        <form
          onSubmit={handleAuthSubmit}
          className="w-full max-w-sm p-6 rounded-2xl bg-slate-950 border border-slate-800 space-y-4"
        >
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <ShieldCheck className="w-6 h-6 text-emerald-400" />
              <h1 className="text-lg font-bold text-white">
                {authMode === 'signup'
                  ? 'Create Account'
                  : authMode === 'forgot'
                  ? 'Reset Password'
                  : 'Sign in to CodeGuard AI'}
              </h1>
            </div>
            <button
              type="button"
              onClick={() => setShowAuthScreen(false)}
              className="text-xs text-slate-400 hover:text-white cursor-pointer"
            >
              Back
            </button>
          </div>
          <p className="text-xs text-slate-400">
            {authMode === 'forgot'
              ? 'Enter your email and we will send you a password reset link.'
              : supabase
              ? 'Powered by Supabase Auth.'
              : 'Local mode: enter any email to continue.'}
          </p>
          {authError && <div className="text-xs text-rose-400">{authError}</div>}
          {authNotice && <div className="text-xs text-emerald-400">{authNotice}</div>}

          {authMode === 'signup' && (
            <input
              id="auth-full-name"
              name="fullName"
              aria-label="Full name"
              type="text"
              required
              placeholder="Full Name"
              value={fullNameInput}
              onChange={(e) => setFullNameInput(e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-sm text-white"
            />
          )}

          <input
            id="auth-email"
            name="email"
            aria-label="Email address"
            type="email"
            required
            placeholder="you@company.com"
            value={emailInput}
            onChange={(e) => setEmailInput(e.target.value)}
            className="w-full px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-sm text-white"
          />

          {authMode !== 'forgot' && (
            <input
              id="auth-password"
              name="password"
              aria-label="Password"
              type="password"
              required
              minLength={6}
              placeholder="Password (min 6 chars)"
              value={passwordInput}
              onChange={(e) => setPasswordInput(e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-sm text-white"
            />
          )}

          {authMode === 'signup' && (
            <input
              id="auth-confirm-password"
              name="confirmPassword"
              aria-label="Confirm password"
              type="password"
              required
              minLength={6}
              placeholder="Confirm Password"
              value={confirmPasswordInput}
              onChange={(e) => setConfirmPasswordInput(e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-sm text-white"
            />
          )}

          {authMode === 'signin' && (
            <div className="text-right">
              <button
                type="button"
                onClick={() => {
                  setAuthMode('forgot');
                  setAuthError(null);
                  setAuthNotice(null);
                }}
                className="text-xs text-slate-400 hover:text-emerald-400 cursor-pointer"
              >
                Forgot password?
              </button>
            </div>
          )}

          <button
            type="submit"
            className="w-full py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-sm font-semibold cursor-pointer"
          >
            {authMode === 'signup'
              ? 'Create Account'
              : authMode === 'forgot'
              ? 'Send Reset Link'
              : 'Sign In'}
          </button>

          <div className="text-center text-xs text-slate-400 pt-1">
            {authMode === 'signin' ? (
              <>
                New here?{' '}
                <button
                  type="button"
                  onClick={() => {
                    setAuthMode('signup');
                    setAuthError(null);
                    setAuthNotice(null);
                  }}
                  className="text-emerald-400 hover:underline font-medium cursor-pointer"
                >
                  Create an account
                </button>
              </>
            ) : (
              <>
                Remember your password?{' '}
                <button
                  type="button"
                  onClick={() => {
                    setAuthMode('signin');
                    setAuthError(null);
                    setAuthNotice(null);
                  }}
                  className="text-emerald-400 hover:underline font-medium cursor-pointer"
                >
                  Sign in
                </button>
              </>
            )}
          </div>
        </form>
      </div>
    );
  }

  const allSecurityFindings = reviews
    .flatMap((r) => r.findings)
    .filter((f) => f.category === 'security' || f.category === 'dependency');

  const severityChartData = analytics
    ? Object.entries(analytics.severity_counts).map(([severity, count]) => ({ severity, count }))
    : [];

  return (
    <div className="flex min-h-screen bg-[#0b0f17] text-slate-100">
      <Sidebar
        activeTab={activeTab}
        onSelect={setActiveTab}
        userEmail={userEmail}
        onSignOut={() => setUserEmail(null)}
      />

      <main className="flex-1 p-6 overflow-y-auto space-y-6">
        <header className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 pb-4">
          <div>
            <h1 className="text-xl font-bold text-white capitalize">{activeTab.replace('_', ' ')}</h1>
            <p className="text-xs text-slate-400">
              AI Engine: <span className="text-emerald-400 font-mono">{health?.ai_provider ?? aiProvider}</span>
              {' · '}Model: <span className="text-slate-200 font-mono">{health?.ai_model ?? 'qwen2.5-coder:7b'}</span>
            </p>
          </div>
          <button
            onClick={handleConnectGitHub}
            className={`px-3.5 py-2 rounded-lg border text-xs font-semibold flex items-center gap-2 cursor-pointer ${
              githubUser
                ? 'bg-emerald-500/15 hover:bg-emerald-500/25 border-emerald-500/40 text-emerald-300'
                : 'bg-slate-900 hover:bg-slate-800 border-slate-700 text-slate-100'
            }`}
          >
            <Github className="w-4 h-4" />
            {githubUser ? `Connected: @${githubUser}` : 'Connect GitHub OAuth'}
          </button>
        </header>

        {apiError && (
          <div className="p-3 rounded-xl bg-amber-950/40 border border-amber-500/30 text-amber-200 text-xs flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 shrink-0 text-amber-400" />
            <span>{apiError}</span>
          </div>
        )}

        {/* OVERVIEW */}
        {activeTab === 'overview' && (
          <div className="space-y-6">
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
              <ScoreCard
                label="Avg Overall Score"
                value={`${analytics?.avg_overall_score ?? 90}/100`}
                accent="emerald"
              />
              <ScoreCard
                label="Avg Security Score"
                value={`${analytics?.avg_security_score ?? 92}/100`}
                accent="sky"
              />
              <ScoreCard label="Total Reviews" value={analytics?.total_reviews ?? 0} accent="slate" />
              <ScoreCard label="Total Findings" value={analytics?.total_findings ?? 0} accent="amber" />
            </div>

            <div className="p-5 rounded-xl bg-slate-900/70 border border-slate-800 space-y-3">
              <h2 className="text-sm font-semibold text-white">Active Analyzers & Infrastructure</h2>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs font-mono">
                <div className="p-3 rounded-lg bg-slate-950 border border-slate-800 flex items-center justify-between">
                  <span>Secret Scanner</span>
                  <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                </div>
                <div className="p-3 rounded-lg bg-slate-950 border border-slate-800 flex items-center justify-between">
                  <span>Semgrep CLI</span>
                  {health?.analyzers.semgrep ? (
                    <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                  ) : (
                    <span className="text-slate-500">optional</span>
                  )}
                </div>
                <div className="p-3 rounded-lg bg-slate-950 border border-slate-800 flex items-center justify-between">
                  <span>ESLint CLI</span>
                  {health?.analyzers.eslint ? (
                    <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                  ) : (
                    <span className="text-slate-500">optional</span>
                  )}
                </div>
                <div className="p-3 rounded-lg bg-slate-950 border border-slate-800 flex items-center justify-between">
                  <span>Supabase</span>
                  {health?.supabase_configured ? (
                    <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                  ) : (
                    <span className="text-amber-400">env unset</span>
                  )}
                </div>
              </div>
            </div>
          </div>
        )}

        {/* PULL REQUESTS & MANUAL REVIEW */}
        {activeTab === 'pull_requests' && (
          <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
            <form
              onSubmit={handleRunReview}
              className="p-5 rounded-xl bg-slate-900/70 border border-slate-800 space-y-4 h-fit"
            >
              <h2 className="text-sm font-bold text-white">Submit Code / PR Diff for Review</h2>
              <div className="grid grid-cols-2 gap-3 text-xs">
                <input
                  id="repo-name"
                  name="repoName"
                  aria-label="Repository full name"
                  value={repoName}
                  onChange={(e) => setRepoName(e.target.value)}
                  placeholder="owner/repo"
                  className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-slate-100"
                />
                <input
                  id="pr-number"
                  name="prNumber"
                  aria-label="Pull Request number"
                  type="number"
                  value={prNumber}
                  onChange={(e) => setPrNumber(Number(e.target.value))}
                  placeholder="PR #"
                  className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-slate-100"
                />
              </div>
              <input
                id="pr-title"
                name="prTitle"
                aria-label="Pull Request title"
                value={prTitle}
                onChange={(e) => setPrTitle(e.target.value)}
                placeholder="PR Title"
                className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-xs text-slate-100"
              />
              <div className="grid grid-cols-2 gap-3 text-xs">
                <input
                  id="file-path"
                  name="filePath"
                  aria-label="File path"
                  value={filePath}
                  onChange={(e) => setFilePath(e.target.value)}
                  placeholder="File path"
                  className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 font-mono text-slate-100"
                />
                <select
                  id="ai-provider"
                  name="aiProvider"
                  aria-label="AI provider"
                  value={aiProvider}
                  onChange={(e) => setAiProvider(e.target.value as AIProviderType)}
                  className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-slate-100"
                >
                  <option value="ollama">Ollama (Local 0.40.26)</option>
                  <option value="groq">Groq (Production)</option>
                </select>
              </div>
              <textarea
                id="patch-text"
                name="patchText"
                aria-label="Unified diff or code patch"
                value={patchText}
                onChange={(e) => setPatchText(e.target.value)}
                rows={8}
                className="w-full p-3 rounded-lg bg-slate-950 border border-slate-700 font-mono text-xs text-emerald-300"
              />
              <button
                type="submit"
                disabled={isAnalyzing}
                className="w-full py-2.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-white text-xs font-bold flex items-center justify-center gap-2 cursor-pointer"
              >
                {isAnalyzing ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
                <span>{isAnalyzing ? 'Analyzing with SAST + Multi-Agent AI...' : 'Run CodeGuard AI Review'}</span>
              </button>
            </form>

            <div className="space-y-4">
              {selectedReview ? (
                <>
                  <div className="p-4 rounded-xl bg-slate-900/80 border border-slate-800 space-y-3">
                    <div className="flex items-center justify-between">
                      <div>
                        <div className="text-sm font-bold text-white">
                          {selectedReview.repo_full_name} #{selectedReview.pr_number}
                        </div>
                        <div className="text-xs text-slate-400">{selectedReview.pr_title}</div>
                      </div>
                      <span
                        className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-bold uppercase border ${
                          selectedReview.gate_status === 'pass'
                            ? 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40'
                            : 'bg-rose-500/20 text-rose-300 border-rose-500/40'
                        }`}
                      >
                        {selectedReview.gate_status === 'pass' ? (
                          <CheckCircle2 className="w-3.5 h-3.5" />
                        ) : (
                          <XCircle className="w-3.5 h-3.5" />
                        )}
                        Gate: {selectedReview.gate_status}
                      </span>
                    </div>

                    <div className="grid grid-cols-3 sm:grid-cols-6 gap-2 text-center font-mono text-xs">
                      <div className="p-2 rounded bg-slate-950 border border-slate-800">
                        <div className="text-[10px] text-slate-400">Overall</div>
                        <div className="font-bold text-white">{selectedReview.scores.overall}</div>
                      </div>
                      <div className="p-2 rounded bg-slate-950 border border-slate-800">
                        <div className="text-[10px] text-slate-400">Security</div>
                        <div className="font-bold text-emerald-400">{selectedReview.scores.security}</div>
                      </div>
                      <div className="p-2 rounded bg-slate-950 border border-slate-800">
                        <div className="text-[10px] text-slate-400">Quality</div>
                        <div className="font-bold text-sky-400">{selectedReview.scores.code_quality}</div>
                      </div>
                      <div className="p-2 rounded bg-slate-950 border border-slate-800">
                        <div className="text-[10px] text-slate-400">Maint.</div>
                        <div className="font-bold text-amber-400">{selectedReview.scores.maintainability}</div>
                      </div>
                      <div className="p-2 rounded bg-slate-950 border border-slate-800">
                        <div className="text-[10px] text-slate-400">Perf.</div>
                        <div className="font-bold text-purple-400">{selectedReview.scores.performance}</div>
                      </div>
                      <div className="p-2 rounded bg-slate-950 border border-slate-800">
                        <div className="text-[10px] text-slate-400">Reliab.</div>
                        <div className="font-bold text-slate-200">{selectedReview.scores.reliability}</div>
                      </div>
                    </div>

                    <p className="text-xs text-slate-300">{selectedReview.summary}</p>
                    {selectedReview.gate_reasons.map((r, i) => (
                      <div key={i} className="text-xs text-rose-300 font-mono">
                        • {r}
                      </div>
                    ))}
                  </div>

                  <div className="space-y-3">
                    {selectedReview.findings.length === 0 ? (
                      <div className="p-6 text-center rounded-xl bg-slate-900/50 border border-slate-800 text-xs text-emerald-400">
                        Zero actionable findings detected.
                      </div>
                    ) : (
                      selectedReview.findings.map((f) => <FindingCard key={f.id} finding={f} />)
                    )}
                  </div>
                </>
              ) : (
                <div className="p-8 text-center rounded-xl bg-slate-900/50 border border-dashed border-slate-800 text-xs text-slate-400">
                  Submit a code diff on the left to run the SAST + Multi-Agent AI review pipeline.
                </div>
              )}
            </div>
          </div>
        )}

        {/* SECURITY CENTER */}
        {activeTab === 'security' && (
          <div className="space-y-4">
            <h2 className="text-sm font-bold text-white">Security Vulnerabilities ({allSecurityFindings.length})</h2>
            {allSecurityFindings.length === 0 ? (
              <div className="p-6 rounded-xl bg-slate-900/60 border border-slate-800 text-xs text-slate-400">
                No security findings yet. Run a PR review to populate the Security Center.
              </div>
            ) : (
              allSecurityFindings.map((f) => <FindingCard key={f.id} finding={f} />)
            )}
          </div>
        )}

        {/* ANALYTICS */}
        {activeTab === 'analytics' && (
          <div className="space-y-6">
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <ScoreCard
                label="Total AI Tokens"
                value={(analytics?.total_tokens ?? 0).toLocaleString()}
                sublabel="From Supabase usage_records"
                accent="sky"
              />
              <ScoreCard
                label="Estimated AI Cost"
                value={`$${(analytics?.total_cost_usd ?? 0).toFixed(4)}`}
                sublabel="Ollama local is $0.00"
                accent="emerald"
              />
              <ScoreCard
                label="Avg Pipeline Latency"
                value={`${analytics?.avg_latency_ms ?? 0} ms`}
                sublabel="SAST + Multi-Agent AI"
                accent="amber"
              />
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="p-5 rounded-xl bg-slate-900/70 border border-slate-800 space-y-3">
              <h2 className="text-sm font-bold text-white">Findings by Severity</h2>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={severityChartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="severity" stroke="#94a3b8" fontSize={12} />
                    <YAxis stroke="#94a3b8" fontSize={12} allowDecimals={false} />
                    <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155' }} />
                    <Bar dataKey="count" fill="#10b981" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="p-5 rounded-xl bg-slate-900/70 border border-slate-800 space-y-3">
              <h2 className="text-sm font-bold text-white">Recent PR Quality Scores</h2>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={analytics?.recent_scores || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="pr" stroke="#94a3b8" fontSize={12} />
                    <YAxis stroke="#94a3b8" fontSize={12} domain={[0, 100]} />
                    <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155' }} />
                    <Bar dataKey="overall" name="Overall" fill="#38bdf8" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="security" name="Security" fill="#10b981" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
            </div>
          </div>
        )}

        {/* SETTINGS */}
        {activeTab === 'settings' && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 max-w-4xl text-xs">
            {/* Profile Details Card */}
            <form
              onSubmit={handleSaveProfile}
              className="p-5 rounded-xl bg-slate-900/70 border border-slate-800 space-y-4"
            >
              <h2 className="text-sm font-bold text-white">Profile Details</h2>
              <div className="space-y-1.5">
                <label htmlFor="profile-full-name" className="text-slate-300 block">Full Name</label>
                <input
                  id="profile-full-name"
                  name="profileFullName"
                  type="text"
                  value={userFullName}
                  onChange={(e) => setUserFullName(e.target.value)}
                  placeholder="Your full name"
                  className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-slate-100"
                />
              </div>
              <div className="space-y-1.5">
                <label htmlFor="profile-email" className="text-slate-300 block">Email</label>
                <input
                  id="profile-email"
                  name="profileEmail"
                  type="email"
                  readOnly
                  value={userEmail || ''}
                  className="w-full px-3 py-2 rounded-lg bg-slate-950/60 border border-slate-800 text-slate-400"
                />
              </div>
              <div className="flex items-center justify-between p-3 rounded-lg bg-slate-950 border border-slate-800">
                <div>
                  <div className="text-slate-400">GitHub Account</div>
                  <div className="font-mono text-white mt-0.5">
                    {githubUser ? `@${githubUser}` : 'Not connected'}
                  </div>
                </div>
                <button
                  type="button"
                  onClick={handleConnectGitHub}
                  className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200 font-medium cursor-pointer"
                >
                  {githubUser ? 'Reconnect' : 'Connect'}
                </button>
              </div>
              {profileSaveMsg && (
                <div className="text-emerald-400 font-medium">{profileSaveMsg}</div>
              )}
              <button
                type="submit"
                className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white font-semibold cursor-pointer"
              >
                Save Profile
              </button>
            </form>

            {/* AI Provider & Quality Gate Policy Card */}
            <div className="p-5 rounded-xl bg-slate-900/70 border border-slate-800 space-y-4">
              <h2 className="text-sm font-bold text-white">AI Provider & Quality Gate Policy</h2>
            <div className="space-y-2">
              <label htmlFor="settings-ai-provider" className="text-slate-300 block">Default AI Engine</label>
              <select
                id="settings-ai-provider"
                name="defaultAiProvider"
                value={aiProvider}
                onChange={(e) => setAiProvider(e.target.value as AIProviderType)}
                className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-slate-100"
              >
                <option value="ollama">Ollama (Local 0.40.26)</option>
                <option value="groq">Groq (Production)</option>
              </select>
            </div>
            <div className="space-y-2">
              <label htmlFor="settings-min-score" className="text-slate-300 block">
                Minimum Overall Quality Score: {gateConfig.min_overall_score}/100
              </label>
              <input
                id="settings-min-score"
                name="minOverallScore"
                type="range"
                min={50}
                max={95}
                value={gateConfig.min_overall_score}
                onChange={(e) => setGateConfig({ ...gateConfig, min_overall_score: Number(e.target.value) })}
                className="w-full accent-emerald-500"
              />
            </div>
            <label htmlFor="settings-block-secrets" className="flex items-center gap-2 text-slate-300">
              <input
                id="settings-block-secrets"
                name="blockOnSecrets"
                type="checkbox"
                checked={gateConfig.block_on_secrets}
                onChange={(e) => setGateConfig({ ...gateConfig, block_on_secrets: e.target.checked })}
              />
              Block PR on exposed secrets (CWE-798)
            </label>
            <label htmlFor="settings-block-critical" className="flex items-center gap-2 text-slate-300">
              <input
                id="settings-block-critical"
                name="blockOnCriticalDeterministic"
                type="checkbox"
                checked={gateConfig.block_on_critical_deterministic}
                onChange={(e) =>
                  setGateConfig({ ...gateConfig, block_on_critical_deterministic: e.target.checked })
                }
              />
              Block PR on critical deterministic SAST findings
            </label>
            </div>
          </div>
        )}

        {/* AUDIT LOGS */}
        {activeTab === 'audit' && (
          <div className="p-5 rounded-xl bg-slate-900/70 border border-slate-800 space-y-2 text-xs font-mono">
            <h2 className="text-sm font-bold text-white font-sans mb-3">Audit Logs</h2>
            {auditLogs.length === 0 ? (
              <p className="text-slate-400 font-sans">No audit events recorded yet.</p>
            ) : (
              auditLogs.map((log) => (
                <div key={log.id} className="p-3 rounded-lg bg-slate-950 border border-slate-800 flex justify-between gap-4">
                  <span className="text-emerald-400">{log.action}</span>
                  <span className="text-slate-300 truncate">{log.resource_id}</span>
                  <span className="text-slate-500">{log.actor_label}</span>
                </div>
              ))
            )}
          </div>
        )}

        {/* REPOSITORIES (Supabase CRUD) */}
        {activeTab === 'repos' && (
          <div className="space-y-4">
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                if (!newRepoInput.includes('/')) return;
                await api.addRepository(newRepoInput.trim());
                setNewRepoInput('');
                await refreshData();
              }}
              className="flex flex-wrap gap-3 p-4 rounded-xl bg-slate-900/70 border border-slate-800"
            >
              <input
                id="new-repo-input"
                name="newRepo"
                aria-label="Repository full name (owner/repo)"
                value={newRepoInput}
                onChange={(e) => setNewRepoInput(e.target.value)}
                placeholder="rayapatiravitheja/my-repo"
                className="flex-1 min-w-[240px] px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-xs font-mono text-white"
              />
              <button
                type="submit"
                className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold cursor-pointer"
              >
                Add Repository
              </button>
            </form>

            <div className="space-y-2">
              {repositories.length === 0 ? (
                <div className="p-6 rounded-xl bg-slate-900/60 border border-slate-800 text-xs text-slate-400">
                  No repositories connected yet.
                </div>
              ) : (
                repositories.map((repo) => (
                  <div
                    key={repo.id}
                    className="p-4 rounded-xl bg-slate-900/70 border border-slate-800 flex flex-wrap items-center justify-between gap-3 text-xs"
                  >
                    <div>
                      <div className="font-mono font-semibold text-white">{repo.full_name}</div>
                      <div className="text-[11px] text-slate-400 mt-0.5">
                        Branch: {repo.default_branch} · Reviews: {repo.reviews_count}
                        {repo.avg_score !== null ? ` · Avg Score: ${repo.avg_score}/100` : ''}
                      </div>
                    </div>
                    <button
                      onClick={async () => {
                        await api.toggleRepository(repo.id, !repo.is_active);
                        await refreshData();
                      }}
                      className={`px-3 py-1 rounded-full border font-semibold cursor-pointer ${
                        repo.is_active
                          ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
                          : 'bg-slate-800 text-slate-400 border-slate-700'
                      }`}
                    >
                      {repo.is_active ? 'Active' : 'Paused'}
                    </button>
                  </div>
                ))
              )}
            </div>
          </div>
        )}

        {/* TEAM (Supabase organization_members) */}
        {activeTab === 'team' && (
          <div className="p-6 rounded-xl bg-slate-900/70 border border-slate-800 text-xs text-slate-300 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-bold text-white">Team Management ({teamMembers.length})</h2>
              <span className="text-[11px] font-mono text-emerald-400">RLS Enabled</span>
            </div>
            {teamMembers.length === 0 ? (
              <p className="text-slate-400">
                No rows in <code className="text-emerald-400">organization_members</code> yet. Sign up via Supabase Auth and assign roles (<code className="text-emerald-400">owner</code>, <code className="text-emerald-400">admin</code>, <code className="text-emerald-400">reviewer</code>, <code className="text-emerald-400">developer</code>, <code className="text-emerald-400">viewer</code>).
              </p>
            ) : (
              <div className="space-y-2">
                {teamMembers.map((m) => (
                  <div key={m.id} className="p-3 rounded-lg bg-slate-950 border border-slate-800 flex items-center justify-between">
                    <div>
                      <div className="font-semibold text-white">{m.full_name || m.email || m.github_username || 'Member'}</div>
                      <div className="text-[11px] text-slate-400">{m.email || m.github_username}</div>
                    </div>
                    <span className="px-2.5 py-0.5 rounded-full bg-emerald-500/15 text-emerald-300 border border-emerald-500/30 font-mono uppercase text-[10px]">
                      {m.role}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  );
}
