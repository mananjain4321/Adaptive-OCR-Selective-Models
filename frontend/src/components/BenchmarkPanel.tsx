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
      className="space-y-6 p-6 bg-white rounded-lg border border-gray-200"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
    >
      <h3 className="text-lg font-semibold text-gray-900">OCR Engine Benchmark</h3>

      {systemStats && (
        <div className="grid grid-cols-4 gap-4 p-4 bg-gray-50 rounded">
          <div>
            <p className="text-xs text-gray-600">CPU</p>
            <p className="text-lg font-bold">{systemStats.cpu_percent?.toFixed(1)}%</p>
          </div>
          <div>
            <p className="text-xs text-gray-600">Memory</p>
            <p className="text-lg font-bold">{systemStats.memory_percent?.toFixed(1)}%</p>
          </div>
          <div>
            <p className="text-xs text-gray-600">GPU</p>
            <p className="text-lg font-bold">
              {systemStats.gpu_available ? `${systemStats.gpu_utilization_percent?.toFixed(1)}%` : 'N/A'}
            </p>
          </div>
          <div>
            <p className="text-xs text-gray-600">Documents</p>
            <p className="text-lg font-bold">{totalPages}</p>
          </div>
        </div>
      )}

      {/* Engine Selection */}
      <div>
        <label className="block text-sm font-semibold text-gray-900 mb-3">
          Select Engines to Benchmark
        </label>
        <div className="grid grid-cols-2 gap-2">
          {availableEngines.map((engine) => (
            <motion.button
              key={engine}
              onClick={() => handleSelectEngine(engine)}
              className={`p-3 rounded border-2 transition-all ${
                selectedEngines.includes(engine)
                  ? 'border-blue-500 bg-blue-50'
                  : 'border-gray-200 bg-white hover:border-gray-300'
              }`}
              whileHover={{ scale: 1.02 }}
            >
              <input
                type="checkbox"
                checked={selectedEngines.includes(engine)}
                onChange={() => {}}
                className="mr-2"
              />
              {engine.toUpperCase()}
            </motion.button>
          ))}
        </div>
      </div>

      {/* Start Button */}
      <button
        onClick={handleStartBenchmark}
        disabled={selectedEngines.length === 0 || isRunning}
        className="w-full py-2 bg-gradient-to-r from-purple-600 to-pink-600 text-white rounded-lg hover:shadow-lg disabled:opacity-50 transition-all"
      >
        {isRunning ? 'Benchmarking...' : 'Start Benchmark'}
      </button>

      {/* Results */}
      {results.length > 0 && <BenchmarkComparison data={results} />}
    </motion.div>
  );
};
