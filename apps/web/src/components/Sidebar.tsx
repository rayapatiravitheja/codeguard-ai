import React from 'react';
import {
  LayoutDashboard,
  GitPullRequest,
  ShieldAlert,
  BarChart3,
  Settings,
  ScrollText,
  FolderGit2,
  Users,
  ShieldCheck,
  LogOut,
} from 'lucide-react';

export type NavTab =
  | 'overview'
  | 'repos'
  | 'pull_requests'
  | 'security'
  | 'analytics'
  | 'settings'
  | 'team'
  | 'audit';

const NAV_ITEMS: Array<{ id: NavTab; label: string; icon: React.ComponentType<{ className?: string }> }> = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard },
  { id: 'pull_requests', label: 'Pull Requests', icon: GitPullRequest },
  { id: 'repos', label: 'Repositories', icon: FolderGit2 },
  { id: 'security', label: 'Security Center', icon: ShieldAlert },
  { id: 'analytics', label: 'Analytics', icon: BarChart3 },
  { id: 'team', label: 'Team', icon: Users },
  { id: 'audit', label: 'Audit Logs', icon: ScrollText },
  { id: 'settings', label: 'Settings', icon: Settings },
];

interface SidebarProps {
  activeTab: NavTab;
  onSelect: (tab: NavTab) => void;
  userEmail: string | null;
  onSignOut: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({ activeTab, onSelect, userEmail, onSignOut }) => {
  return (
    <aside className="w-60 shrink-0 bg-slate-950 border-r border-slate-800/80 flex flex-col justify-between p-4 min-h-screen">
      <div className="space-y-6">
        <div className="flex items-center gap-2.5 px-2">
          <div className="w-9 h-9 rounded-lg bg-emerald-600/20 border border-emerald-500/40 flex items-center justify-center text-emerald-400">
            <ShieldCheck className="w-5 h-5" />
          </div>
          <div>
            <div className="text-sm font-bold text-white leading-tight">CodeGuard AI</div>
            <div className="text-[11px] text-slate-400">FastAPI · Ollama · Groq</div>
          </div>
        </div>

        <nav className="space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => onSelect(item.id)}
                className={`w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-xs font-medium transition-colors cursor-pointer ${
                  active
                    ? 'bg-emerald-500/15 text-emerald-300 border border-emerald-500/30'
                    : 'text-slate-400 hover:text-slate-100 hover:bg-slate-900 border border-transparent'
                }`}
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>
      </div>

      <div className="pt-4 border-t border-slate-800/80 space-y-2">
        {userEmail && (
          <div className="px-2 text-[11px] text-slate-400 truncate" title={userEmail}>
            {userEmail}
          </div>
        )}
        <button
          onClick={onSignOut}
          className="w-full flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs text-slate-400 hover:text-rose-300 hover:bg-rose-500/10 transition-colors cursor-pointer"
        >
          <LogOut className="w-3.5 h-3.5" />
          <span>Sign Out</span>
        </button>
      </div>
    </aside>
  );
};
