import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { extractBatch, getSystemStats } from '../services/api';
import { BenchmarkComparison } from '../benchmark/BenchmarkComparison';

interface BenchmarkProps {
  jobId: string;
  totalPages: number;
}

export const BenchmarkPanel: React.FC<BenchmarkProps> = ({ jobId, totalPages }) => {
  const [selectedEngines, setSelectedEngines] = useState<string[]>([]);
  const [isRunning, setIsRunning] = useState(false);
  const [results, setResults] = useState<any[]>([]);
  const [systemStats, setSystemStats] = useState<any>(null);

  const availableEngines = [
    'paddleocr',
    'tesseract',
    'easyocr',
    'surya',
    'trocr',
    'doctr',
  ];

  useEffect(() => {
    const fetchStats = async () => {
      try {
        const stats = await getSystemStats();
        setSystemStats(stats.stats);
      } catch (error) {
        console.error('Failed to fetch system stats:', error);
      }
    };

    fetchStats();
  }, []);

  const handleSelectEngine = (engine: string) => {
    setSelectedEngines((prev) =>
      prev.includes(engine)
        ? prev.filter((e) => e !== engine)
        : [...prev, engine]
    );
  };

  const handleStartBenchmark = async () => {
    if (selectedEngines.length === 0) return;

    try {
      setIsRunning(true);
      const response = await extractBatch(jobId, selectedEngines);

      if (response.status === 'success') {
        const engineResults = Object.entries(response.benchmark_results.engines || {}).map(
          ([engine, data]: [string, any]) => ({
            engine,
            processingTime: data.extraction_time || 0,
            accuracy: data.confidence || 0,
            pagesPerSecond: data.pages_per_second || 0,
          })
        );
        setResults(engineResults);
      }
    } catch (error) {
      console.error('Benchmark failed:', error);
    } finally {
      setIsRunning(false);
    }
  };

  return (
    <motion.div
      className="space-y-6 rounded-md border border-slate-800 bg-slate-900/70 p-6"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
    >
      <h3 className="text-lg font-semibold text-slate-100">OCR Engine Benchmark</h3>

      {systemStats && (
        <div className="grid grid-cols-2 gap-4 rounded border border-slate-800 bg-slate-950 p-4 md:grid-cols-4">
          <div>
            <p className="text-xs text-slate-400">CPU</p>
            <p className="text-lg font-bold text-slate-100">{systemStats.cpu_percent?.toFixed(1)}%</p>
          </div>
          <div>
            <p className="text-xs text-slate-400">Memory</p>
            <p className="text-lg font-bold text-slate-100">{systemStats.memory_percent?.toFixed(1)}%</p>
          </div>
          <div>
            <p className="text-xs text-slate-400">GPU</p>
            <p className="text-lg font-bold text-slate-100">
              {systemStats.gpu_available ? `${systemStats.gpu_utilization_percent?.toFixed(1)}%` : 'N/A'}
            </p>
          </div>
          <div>
            <p className="text-xs text-slate-400">Documents</p>
            <p className="text-lg font-bold text-slate-100">{totalPages}</p>
          </div>
        </div>
      )}

      {/* Engine Selection */}
      <div>
        <label className="mb-3 block text-sm font-semibold text-slate-200">
          Select Engines to Benchmark
        </label>
        <div className="grid grid-cols-2 gap-2">
          {availableEngines.map((engine) => (
            <motion.button
              key={engine}
              onClick={() => handleSelectEngine(engine)}
              className={`p-3 rounded-md border transition-all ${
                selectedEngines.includes(engine)
                  ? 'border-cyan-400 bg-slate-900'
                  : 'border-slate-700 bg-slate-950 hover:border-slate-500'
              }`}
              whileHover={{ y: -2, scale: 1.01 }}
            >
              <input
                type="checkbox"
                checked={selectedEngines.includes(engine)}
                onChange={() => {}}
                className="mr-2"
              />
              <span className="text-slate-200">{engine.toUpperCase()}</span>
            </motion.button>
          ))}
        </div>
      </div>

      {/* Start Button */}
      <button
        onClick={handleStartBenchmark}
        disabled={selectedEngines.length === 0 || isRunning}
        className="w-full rounded-md bg-gradient-to-r from-cyan-500 to-blue-500 py-2 text-slate-950 transition-all hover:shadow-lg disabled:opacity-50"
      >
        {isRunning ? 'Benchmarking...' : 'Start Benchmark'}
      </button>

      {/* Results */}
      {results.length > 0 && <BenchmarkComparison data={results} />}
    </motion.div>
  );
};
