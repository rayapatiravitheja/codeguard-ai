import React from 'react';
import { Finding } from '../types';
import { ShieldAlert, Bug, Gauge, Sparkles, CheckCircle2, FileCode } from 'lucide-react';

const SEVERITY_BADGE: Record<Finding['severity'], string> = {
  critical: 'bg-rose-500/20 text-rose-300 border-rose-500/40',
  high: 'bg-amber-500/20 text-amber-300 border-amber-500/40',
  medium: 'bg-sky-500/20 text-sky-300 border-sky-500/40',
  low: 'bg-slate-700/60 text-slate-300 border-slate-600',
  info: 'bg-slate-800 text-slate-400 border-slate-700',
};

function CategoryIcon({ category }: { category: Finding['category'] }) {
  if (category === 'security' || category === 'dependency') return <ShieldAlert className="w-3.5 h-3.5 text-rose-400" />;
  if (category === 'bug') return <Bug className="w-3.5 h-3.5 text-amber-400" />;
  if (category === 'performance') return <Gauge className="w-3.5 h-3.5 text-sky-400" />;
  return <Sparkles className="w-3.5 h-3.5 text-emerald-400" />;
}

export const FindingCard: React.FC<{ finding: Finding }> = ({ finding }) => {
  return (
    <div className="p-4 rounded-xl bg-slate-900/80 border border-slate-800 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <span className={`px-2 py-0.5 rounded text-[11px] font-bold uppercase border ${SEVERITY_BADGE[finding.severity]}`}>
            {finding.severity}
          </span>
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-slate-800 border border-slate-700 text-[11px] text-slate-300">
            <CategoryIcon category={finding.category} />
            {finding.category}
          </span>
          <span className="px-2 py-0.5 rounded bg-slate-800/80 text-[11px] font-mono text-slate-400">
            {finding.source}
          </span>
          {finding.cwe && (
            <span className="px-2 py-0.5 rounded bg-rose-950/60 border border-rose-500/30 text-[11px] font-mono text-rose-300">
              {finding.cwe}
            </span>
          )}
          <span className="inline-flex items-center gap-1 text-[11px] font-mono text-emerald-400">
            <CheckCircle2 className="w-3 h-3" />
            {Math.round(finding.confidence * 100)}%
          </span>
        </div>

        <div className="inline-flex items-center gap-1 text-[11px] font-mono text-slate-400">
          <FileCode className="w-3.5 h-3.5 text-sky-400" />
          {finding.file_path}:{finding.line_number}
        </div>
      </div>

      <div>
        <h4 className="text-sm font-semibold text-white">{finding.issue}</h4>
        <p className="text-xs text-slate-300 mt-1 leading-relaxed">{finding.explanation}</p>
      </div>

      <pre className="p-3 rounded-lg bg-slate-950 border border-slate-800 text-xs font-mono text-rose-300 overflow-x-auto">
        {finding.evidence}
      </pre>

      {finding.suggested_fix && (
        <div className="p-3 rounded-lg bg-emerald-950/30 border border-emerald-500/30 text-xs text-emerald-200">
          <span className="font-semibold text-emerald-400">Suggested Fix: </span>
          {finding.suggested_fix}
        </div>
      )}
    </div>
  );
};
