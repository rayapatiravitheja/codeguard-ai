import {
  AnalyticsSummary,
  AuditLogEntry,
  GateConfig,
  HealthStatus,
  ReviewReport,
} from '../types';

const API_BASE = (import.meta.env.VITE_API_URL as string) || 'http://localhost:8000';

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(init?.headers || {}) },
    ...init,
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `HTTP ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export interface RepositoryItem {
  id: string;
  full_name: string;
  default_branch: string;
  is_active: boolean;
  is_private: boolean;
  reviews_count: number;
  avg_score: number | null;
  created_at: string;
}

export interface TeamMember {
  id: string;
  role: string;
  email?: string | null;
  full_name?: string | null;
  github_username?: string | null;
  created_at: string;
}

export const api = {
  getHealth: () => request<HealthStatus>('/api/health'),
  getReviews: () => request<{ reviews: ReviewReport[] }>('/api/reviews'),
  getAnalytics: () => request<AnalyticsSummary>('/api/analytics'),
  getAuditLogs: () => request<{ logs: AuditLogEntry[] }>('/api/audit-logs'),
  getTeam: () => request<{ members: TeamMember[] }>('/api/team'),
  getRepositories: () => request<{ repositories: RepositoryItem[] }>('/api/repos'),
  addRepository: (full_name: string, default_branch = 'main') =>
    request<{ repository: RepositoryItem }>('/api/repos', {
      method: 'POST',
      body: JSON.stringify({ full_name, default_branch }),
    }),
  toggleRepository: (repoId: string, is_active: boolean) =>
    request<{ repository: RepositoryItem }>(`/api/repos/${repoId}`, {
      method: 'PATCH',
      body: JSON.stringify({ is_active }),
    }),
  getGitHubOAuthUrl: () => request<{ url: string; redirect_uri: string }>('/api/auth/github/url'),
  analyzeDiff: (payload: {
    repo_full_name: string;
    pr_number: number;
    pr_title: string;
    files: Array<{ path: string; status: 'added' | 'modified' | 'deleted' | 'renamed'; patch: string }>;
    ai_provider: 'ollama' | 'groq';
    gate_config: GateConfig;
  }) =>
    request<ReviewReport>('/api/reviews/analyze', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
};
