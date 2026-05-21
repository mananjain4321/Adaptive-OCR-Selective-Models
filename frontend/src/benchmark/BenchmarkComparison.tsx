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
    return <div className="text-center text-gray-500">No benchmark data available</div>;
  }

  return (
    <motion.div
      className="space-y-6 p-6 bg-white rounded-lg border border-gray-200"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
    >
      <h3 className="text-lg font-semibold text-gray-900">OCR Engine Benchmark</h3>

      {/* Processing Time Comparison */}
      <div>
        <h4 className="text-sm font-semibold text-gray-700 mb-3">Processing Time (seconds)</h4>
        <ResponsiveContainer width="100%" height={300}>
          <BarChart data={data}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="engine" />
            <YAxis />
            <Tooltip />
            <Bar dataKey="processingTime" fill="#3b82f6" />
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Accuracy Comparison */}
      <div>
        <h4 className="text-sm font-semibold text-gray-700 mb-3">Accuracy (%)</h4>
        <ResponsiveContainer width="100%" height={300}>
          <BarChart data={data}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="engine" />
            <YAxis />
            <Tooltip />
            <Bar dataKey="accuracy" fill="#10b981" />
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Pages Per Second */}
      <div>
        <h4 className="text-sm font-semibold text-gray-700 mb-3">Speed (Pages/Second)</h4>
        <ResponsiveContainer width="100%" height={300}>
          <LineChart data={data}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="engine" />
            <YAxis />
            <Tooltip />
            <Line type="monotone" dataKey="pagesPerSecond" stroke="#8b5cf6" strokeWidth={2} />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* Summary Table */}
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-gray-50">
              <th className="px-4 py-2 text-left font-semibold text-gray-900">Engine</th>
              <th className="px-4 py-2 text-right font-semibold text-gray-900">Time (s)</th>
              <th className="px-4 py-2 text-right font-semibold text-gray-900">Accuracy</th>
              <th className="px-4 py-2 text-right font-semibold text-gray-900">Speed</th>
            </tr>
          </thead>
          <tbody>
            {data.map((row, idx) => (
              <tr key={idx} className={idx % 2 === 0 ? 'bg-white' : 'bg-gray-50'}>
                <td className="px-4 py-2 text-gray-900">{row.engine}</td>
                <td className="px-4 py-2 text-right text-gray-600">{row.processingTime.toFixed(2)}</td>
                <td className="px-4 py-2 text-right text-gray-600">{(row.accuracy * 100).toFixed(1)}%</td>
                <td className="px-4 py-2 text-right text-gray-600">{row.pagesPerSecond.toFixed(2)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </motion.div>
  );
};
