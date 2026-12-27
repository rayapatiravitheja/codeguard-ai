import React from 'react';

interface ScoreCardProps {
  label: string;
  value: number | string;
  sublabel?: string;
  accent?: 'emerald' | 'amber' | 'rose' | 'sky' | 'slate';
}

const ACCENT_MAP = {
  emerald: 'text-emerald-400 border-emerald-500/20',
  amber: 'text-amber-400 border-amber-500/20',
  rose: 'text-rose-400 border-rose-500/20',
  sky: 'text-sky-400 border-sky-500/20',
  slate: 'text-slate-100 border-slate-800',
};

export const ScoreCard: React.FC<ScoreCardProps> = ({ label, value, sublabel, accent = 'slate' }) => {
  return (
    <div className={`p-4 rounded-xl bg-slate-900/70 border ${ACCENT_MAP[accent]} space-y-1`}>
      <div className="text-[11px] uppercase tracking-wider text-slate-400 font-semibold">{label}</div>
      <div className={`text-2xl font-bold font-mono ${ACCENT_MAP[accent].split(' ')[0]}`}>{value}</div>
      {sublabel && <div className="text-[11px] text-slate-500">{sublabel}</div>}
    </div>
  );
};
