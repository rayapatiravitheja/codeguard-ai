import React from 'react';
import {
  ShieldCheck,
  Github,
  ArrowRight,
  Bug,
  ShieldAlert,
  Gauge,
  GitPullRequest,
  FileBarChart2,
  Terminal,
  CheckCircle2,
  XCircle,
} from 'lucide-react';

interface LandingPageProps {
  onConnectGitHub: () => void;
  onOpenAuth: (mode: 'signin' | 'signup') => void;
  onEnterDemo: () => void;
}

const FEATURES = [
  {
    icon: ShieldCheck,
    title: 'AI-powered code review',
    desc: 'Concurrent Bug, Security, Performance, and Quality agents powered by local Ollama (0.40.26) or Groq in production.',
    accent: 'text-emerald-400 bg-emerald-500/10 border-emerald-500/20',
  },
  {
    icon: ShieldAlert,
    title: 'Security vulnerability detection',
    desc: 'Catches SQL injection (CWE-89), XSS (CWE-79), hardcoded secrets (CWE-798), eval() injection, and auth flaws.',
    accent: 'text-rose-400 bg-rose-500/10 border-rose-500/20',
  },
  {
    icon: Bug,
    title: 'Bug and performance detection',
    desc: 'Flags null dereferences, unhandled errors, N+1 queries, and inefficient loops with concrete fix suggestions.',
    accent: 'text-amber-400 bg-amber-500/10 border-amber-500/20',
  },
  {
    icon: GitPullRequest,
    title: 'GitHub pull request integration',
    desc: 'Native GitHub App webhooks with HMAC-SHA256 verification, inline comments, and Quality Gate Check Runs.',
    accent: 'text-sky-400 bg-sky-500/10 border-sky-500/20',
  },
  {
    icon: FileBarChart2,
    title: 'Automated review reports',
    desc: 'Tracks 6 independent quality scores, findings history, token costs, and audit logs inside Supabase PostgreSQL.',
    accent: 'text-purple-400 bg-purple-500/10 border-purple-500/20',
  },
];

const STEPS = [
  {
    num: '01',
    title: 'Connect your GitHub repository.',
    desc: 'Install the CodeGuard AI GitHub App or authenticate with GitHub OAuth in one click.',
  },
  {
    num: '02',
    title: 'Open or update a pull request.',
    desc: 'GitHub sends a signed webhook payload to FastAPI, verified with HMAC-SHA256 and tracked for idempotency.',
  },
  {
    num: '03',
    title: 'CodeGuard AI analyzes the changes.',
    desc: 'Deterministic SAST scanners and your local Ollama-powered multi-agent engine inspect the exact diff lines.',
  },
  {
    num: '04',
    title: 'Receive review findings and recommendations.',
    desc: 'Get inline PR comments, a summary scorecard, and a Quality Gate Check Run directly on GitHub.',
  },
];

export const LandingPage: React.FC<LandingPageProps> = ({
  onConnectGitHub,
  onOpenAuth,
  onEnterDemo,
}) => {
  return (
    <div className="min-h-screen bg-[#0b0f17] text-slate-100">
      {/* Top Navbar */}
      <header className="sticky top-0 z-20 backdrop-blur-md bg-[#0b0f17]/80 border-b border-slate-800/80">
        <div className="max-w-6xl mx-auto px-5 h-16 flex items-center justify-between gap-4">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-emerald-500/15 border border-emerald-500/30 flex items-center justify-center text-emerald-400">
              <ShieldCheck className="w-5 h-5" />
            </div>
            <span className="font-bold text-sm tracking-tight text-white">CodeGuard AI</span>
          </div>

          <nav className="hidden md:flex items-center gap-6 text-xs text-slate-400">
            <a href="#preview" className="hover:text-white transition-colors">Preview</a>
            <a href="#features" className="hover:text-white transition-colors">Features</a>
            <a href="#how-it-works" className="hover:text-white transition-colors">How it works</a>
          </nav>

          <div className="flex items-center gap-2">
            <button
              onClick={() => onOpenAuth('signin')}
              className="px-3 py-1.5 rounded-lg text-xs font-medium text-slate-300 hover:text-white hover:bg-slate-800 transition-colors cursor-pointer"
            >
              Sign In
            </button>
            <button
              onClick={() => onOpenAuth('signup')}
              className="px-3.5 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-semibold text-white transition-colors cursor-pointer"
            >
              Create Account
            </button>
          </div>
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-5 py-16 md:py-24 space-y-24">
        {/* 1. Hero Section */}
        <section className="text-center max-w-3xl mx-auto space-y-6">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-slate-900 border border-slate-800 text-[11px] font-mono text-emerald-400">
            <Terminal className="w-3.5 h-3.5" />
            <span>Ollama Local · Groq Cloud · GitHub App · Supabase RLS</span>
          </div>

          <h1 className="text-4xl md:text-6xl font-extrabold tracking-tight text-white leading-tight">
            Ship Better Code.{' '}
            <span className="text-emerald-400">Catch Bugs Before They Ship.</span>
          </h1>

          <p className="text-base md:text-lg text-slate-400 leading-relaxed">
            AI-powered GitHub pull request reviews that detect bugs, security vulnerabilities, and performance issues.
          </p>

          <div className="flex flex-wrap items-center justify-center gap-3 pt-2">
            <button
              onClick={onConnectGitHub}
              className="px-5 py-3 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-sm font-semibold flex items-center gap-2 transition-colors cursor-pointer shadow-lg shadow-emerald-950/50"
            >
              <Github className="w-4 h-4" />
              <span>Connect GitHub</span>
            </button>
            <a
              href="#features"
              className="px-5 py-3 rounded-xl bg-slate-900 hover:bg-slate-800 border border-slate-700 text-slate-200 text-sm font-semibold flex items-center gap-2 transition-colors"
            >
              <span>Explore Features</span>
              <ArrowRight className="w-4 h-4" />
            </a>
            <button
              onClick={onEnterDemo}
              className="px-4 py-3 rounded-xl text-slate-400 hover:text-white text-sm font-medium transition-colors cursor-pointer"
            >
              Open Dashboard →
            </button>
          </div>
        </section>

        {/* 2. Product Preview */}
        <section id="preview" className="scroll-mt-24">
          <div className="rounded-2xl bg-slate-950 border border-slate-800 overflow-hidden shadow-2xl">
            {/* Window bar */}
            <div className="px-4 py-3 bg-slate-900/90 border-b border-slate-800 flex flex-wrap items-center justify-between gap-2 text-xs font-mono">
              <div className="flex items-center gap-2">
                <span className="w-2.5 h-2.5 rounded-full bg-rose-500/80" />
                <span className="w-2.5 h-2.5 rounded-full bg-amber-500/80" />
                <span className="w-2.5 h-2.5 rounded-full bg-emerald-500/80" />
                <span className="ml-2 text-slate-300">rayapatiravitheja/Java-Programming · PR #1 · test_scan.ts</span>
              </div>
              <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-rose-500/15 border border-rose-500/30 text-rose-300 text-[11px] font-bold">
                <XCircle className="w-3.5 h-3.5" />
                Quality Gate: FAIL (75/100)
              </span>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 divide-y lg:divide-y-0 lg:divide-x divide-slate-800">
              {/* Diff preview */}
              <div className="lg:col-span-2 p-5 font-mono text-xs space-y-3 overflow-x-auto">
                <div className="space-y-1">
                  <div className="px-3 py-1.5 rounded bg-rose-500/10 border border-rose-500/20 text-rose-200">
                    <span className="text-slate-500 mr-3">1</span>
                    <span className="text-rose-400 mr-2">+</span>
                    const apiKey = &quot;sk_live_1234567890abcdefghij&quot;;
                  </div>
                  <div className="ml-6 p-3 rounded-lg bg-slate-900 border border-slate-800 font-sans text-xs space-y-1">
                    <div className="flex items-center gap-2">
                      <span className="px-1.5 py-0.5 rounded bg-rose-500/20 text-rose-300 text-[10px] font-bold uppercase">Critical</span>
                      <span className="font-mono text-[10px] text-rose-300">CWE-798</span>
                      <span className="font-semibold text-white">Stripe Secret Key Exposed</span>
                    </div>
                    <p className="text-slate-400">Move the credential to environment variables and rotate it immediately.</p>
                  </div>
                </div>

                <div className="space-y-1">
                  <div className="px-3 py-1.5 rounded bg-rose-500/10 border border-rose-500/20 text-rose-200">
                    <span className="text-slate-500 mr-3">2</span>
                    <span className="text-rose-400 mr-2">+</span>
                    const q = &quot;SELECT * FROM users WHERE id = &quot; + userId;
                  </div>
                  <div className="ml-6 p-3 rounded-lg bg-slate-900 border border-slate-800 font-sans text-xs space-y-1">
                    <div className="flex items-center gap-2">
                      <span className="px-1.5 py-0.5 rounded bg-rose-500/20 text-rose-300 text-[10px] font-bold uppercase">Critical</span>
                      <span className="font-mono text-[10px] text-rose-300">CWE-89</span>
                      <span className="font-semibold text-white">Potential SQL Injection</span>
                    </div>
                    <p className="text-slate-400">Use parameterized queries instead of string concatenation.</p>
                  </div>
                </div>

                <div className="px-3 py-1.5 rounded bg-amber-500/10 border border-amber-500/20 text-amber-200">
                  <span className="text-slate-500 mr-3">3</span>
                  <span className="text-amber-400 mr-2">+</span>
                  eval(userInput); <span className="text-slate-500">// Flagged: CWE-95 Code Injection</span>
                </div>
              </div>

              {/* Score summary */}
              <div className="p-5 space-y-4">
                <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">Review Summary</div>
                <div className="grid grid-cols-2 gap-2.5 font-mono text-xs">
                  <div className="p-3 rounded-lg bg-slate-900 border border-slate-800">
                    <div className="text-[10px] text-slate-400">Overall</div>
                    <div className="text-lg font-bold text-white">75/100</div>
                  </div>
                  <div className="p-3 rounded-lg bg-slate-900 border border-slate-800">
                    <div className="text-[10px] text-slate-400">Security</div>
                    <div className="text-lg font-bold text-rose-400">34/100</div>
                  </div>
                  <div className="p-3 rounded-lg bg-slate-900 border border-slate-800">
                    <div className="text-[10px] text-slate-400">Quality</div>
                    <div className="text-lg font-bold text-emerald-400">100/100</div>
                  </div>
                  <div className="p-3 rounded-lg bg-slate-900 border border-slate-800">
                    <div className="text-[10px] text-slate-400">Reliability</div>
                    <div className="text-lg font-bold text-sky-400">79/100</div>
                  </div>
                </div>
                <div className="p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/20 text-[11px] text-emerald-300 flex items-start gap-2">
                  <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5" />
                  <span>Posted inline comments + Check Run in ~15 seconds. Human approval always required.</span>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* 3. Core Features */}
        <section id="features" className="scroll-mt-24 space-y-8">
          <div className="text-center space-y-2">
            <h2 className="text-2xl md:text-3xl font-bold text-white">Core Features</h2>
            <p className="text-sm text-slate-400">Everything you need for automated, reliable pull request security reviews.</p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {FEATURES.map((feat) => {
              const Icon = feat.icon;
              return (
                <div
                  key={feat.title}
                  className="p-6 rounded-2xl bg-slate-900/60 border border-slate-800 hover:border-slate-700 transition-colors space-y-3"
                >
                  <div className={`w-10 h-10 rounded-xl border flex items-center justify-center ${feat.accent}`}>
                    <Icon className="w-5 h-5" />
                  </div>
                  <h3 className="text-sm font-semibold text-white">{feat.title}</h3>
                  <p className="text-xs text-slate-400 leading-relaxed">{feat.desc}</p>
                </div>
              );
            })}
          </div>
        </section>

        {/* 4. How It Works */}
        <section id="how-it-works" className="scroll-mt-24 space-y-8">
          <div className="text-center space-y-2">
            <h2 className="text-2xl md:text-3xl font-bold text-white">How It Works</h2>
            <p className="text-sm text-slate-400">From pull request open to actionable feedback in four automated steps.</p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {STEPS.map((step) => (
              <div key={step.num} className="p-5 rounded-2xl bg-slate-950 border border-slate-800 space-y-3">
                <div className="text-xs font-mono font-bold text-emerald-400">STEP {step.num}</div>
                <h3 className="text-sm font-semibold text-white leading-snug">{step.title}</h3>
                <p className="text-xs text-slate-400 leading-relaxed">{step.desc}</p>
              </div>
            ))}
          </div>
        </section>

        {/* 5. Final CTA */}
        <section className="rounded-2xl bg-gradient-to-br from-emerald-950/50 via-slate-900 to-slate-950 border border-emerald-500/30 p-8 md:p-12 text-center space-y-5">
          <Gauge className="w-8 h-8 text-emerald-400 mx-auto" />
          <h2 className="text-2xl md:text-4xl font-bold text-white">Make Every Pull Request Safer.</h2>
          <p className="text-sm text-slate-300">Connect GitHub and start reviewing.</p>
          <div className="flex flex-wrap items-center justify-center gap-3 pt-1">
            <button
              onClick={onConnectGitHub}
              className="px-5 py-3 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-sm font-semibold flex items-center gap-2 transition-colors cursor-pointer"
            >
              <Github className="w-4 h-4" />
              <span>Connect GitHub</span>
            </button>
            <button
              onClick={() => onOpenAuth('signup')}
              className="px-5 py-3 rounded-xl bg-slate-900 hover:bg-slate-800 border border-slate-700 text-slate-200 text-sm font-semibold transition-colors cursor-pointer"
            >
              Create Free Account
            </button>
          </div>
        </section>
      </main>

      <footer className="border-t border-slate-800/80 py-6 text-center text-xs text-slate-500">
        CodeGuard AI · MIT License · FastAPI + React + Supabase + Ollama / Groq
      </footer>
    </div>
  );
};
