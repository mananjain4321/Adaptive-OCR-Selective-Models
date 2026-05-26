import React, { useMemo } from 'react';
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';

interface ConfidenceAnalyticsProps {
  pageConfidences?: Record<number, number>;
  confidence: number;
}

export const ConfidenceAnalytics: React.FC<ConfidenceAnalyticsProps> = ({ pageConfidences, confidence }) => {
  const data = useMemo(() => {
    const entries = Object.entries(pageConfidences || {})
      .map(([k, raw]) => {
        const value = typeof raw === 'number' ? raw : 0;
        const normalized = value <= 1 ? value * 100 : value;
        return { page: `P${k}`, score: Math.max(0, Math.min(100, normalized)) };
      })
      .sort((a, b) => Number(a.page.slice(1)) - Number(b.page.slice(1)));
    return entries.slice(0, 12);
  }, [pageConfidences]);

  const overall = Math.round((confidence || 0) * 100);

  return (
    <div className="rounded-md border border-slate-800 bg-slate-900/70 p-4">
      <div className="mb-2 flex items-center justify-between">
        <h3 className="text-sm font-semibold text-slate-200">Confidence Heatmap</h3>
        <p className="text-xs text-slate-400">Overall: {overall}%</p>
      </div>
      {data.length === 0 ? (
        <div className="h-36 animate-pulse rounded bg-slate-800/60" />
      ) : (
        <div className="h-44">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={data}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="page" tick={{ fill: '#94a3b8', fontSize: 11 }} />
              <YAxis tick={{ fill: '#94a3b8', fontSize: 11 }} domain={[0, 100]} />
              <Tooltip
                contentStyle={{ background: '#0f172a', border: '1px solid #334155', borderRadius: 8 }}
                labelStyle={{ color: '#cbd5e1' }}
              />
              <Bar dataKey="score" radius={[4, 4, 0, 0]}>
                {data.map((item) => (
                  <Cell
                    key={item.page}
                    fill={item.score > 75 ? '#34d399' : item.score > 45 ? '#f59e0b' : '#f87171'}
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  );
};

