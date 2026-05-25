import React from 'react';
import { motion } from 'framer-motion';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, LineChart, Line } from 'recharts';

interface BenchmarkData {
  engine: string;
  processingTime: number;
  accuracy: number;
  pagesPerSecond: number;
}

interface BenchmarkComparisonProps {
  data: BenchmarkData[];
}

export const BenchmarkComparison: React.FC<BenchmarkComparisonProps> = ({ data }) => {
  if (!data || data.length === 0) {
    return <div className="text-center text-slate-400">No benchmark data available</div>;
  }

  return (
    <motion.div
      className="space-y-6 rounded-md border border-slate-800 bg-slate-900/70 p-6"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
    >
      <h3 className="text-lg font-semibold text-slate-100">OCR Engine Benchmark</h3>

      {/* Processing Time Comparison */}
      <div>
        <h4 className="mb-3 text-sm font-semibold text-slate-300">Processing Time (seconds)</h4>
        <ResponsiveContainer width="100%" height={300}>
          <BarChart data={data}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
            <XAxis dataKey="engine" tick={{ fill: '#94a3b8', fontSize: 11 }} />
            <YAxis tick={{ fill: '#94a3b8', fontSize: 11 }} />
            <Tooltip />
            <Bar dataKey="processingTime" fill="#3b82f6" />
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Accuracy Comparison */}
      <div>
        <h4 className="mb-3 text-sm font-semibold text-slate-300">Accuracy (%)</h4>
        <ResponsiveContainer width="100%" height={300}>
          <BarChart data={data}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
            <XAxis dataKey="engine" tick={{ fill: '#94a3b8', fontSize: 11 }} />
            <YAxis tick={{ fill: '#94a3b8', fontSize: 11 }} />
            <Tooltip />
            <Bar dataKey="accuracy" fill="#10b981" />
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Pages Per Second */}
      <div>
        <h4 className="mb-3 text-sm font-semibold text-slate-300">Speed (Pages/Second)</h4>
        <ResponsiveContainer width="100%" height={300}>
          <LineChart data={data}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
            <XAxis dataKey="engine" tick={{ fill: '#94a3b8', fontSize: 11 }} />
            <YAxis tick={{ fill: '#94a3b8', fontSize: 11 }} />
            <Tooltip />
            <Line type="monotone" dataKey="pagesPerSecond" stroke="#8b5cf6" strokeWidth={2} />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* Summary Table */}
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-slate-950">
              <th className="px-4 py-2 text-left font-semibold text-slate-200">Engine</th>
              <th className="px-4 py-2 text-right font-semibold text-slate-200">Time (s)</th>
              <th className="px-4 py-2 text-right font-semibold text-slate-200">Accuracy</th>
              <th className="px-4 py-2 text-right font-semibold text-slate-200">Speed</th>
            </tr>
          </thead>
          <tbody>
            {data.map((row, idx) => {
              const accuracy = row.accuracy <= 1 ? row.accuracy * 100 : row.accuracy;
              return (
                <tr key={idx} className={idx % 2 === 0 ? 'bg-slate-900/60' : 'bg-slate-950/80'}>
                  <td className="px-4 py-2 text-slate-100">{row.engine}</td>
                  <td className="px-4 py-2 text-right text-slate-300">{row.processingTime.toFixed(2)}</td>
                  <td className="px-4 py-2 text-right text-slate-300">{accuracy.toFixed(1)}%</td>
                  <td className="px-4 py-2 text-right text-slate-300">{row.pagesPerSecond.toFixed(2)}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </motion.div>
  );
};
