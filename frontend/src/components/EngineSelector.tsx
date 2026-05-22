import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { getOCREngines } from '../services/api';
import { useAppStore } from '../store/appStore';

interface Engine {
  name: string;
  display_name: string;
  initialized: boolean;
  available: boolean;
  runtime_status: 'READY' | 'LOADING' | 'FAILED' | 'INSTALLING' | 'MISSING_MODEL' | 'INCOMPATIBLE_PYTHON';
  reason?: string;
  gpu_supported: boolean;
  supported_languages: string[];
  model_size_mb: number;
}

export const EngineSelector: React.FC = () => {
  const [engines, setEngines] = useState<Engine[]>([]);
  const [loading, setLoading] = useState(true);
  const selectedEngine = useAppStore((state) => state.selectedEngine);
  const setSelectedEngine = useAppStore((state) => state.setSelectedEngine);

  useEffect(() => {
    const loadEngines = async () => {
      try {
        const response = await getOCREngines();
        if (response.status === 'success') {
          const list: Engine[] = response.engines || [];
          setEngines(list);
          if (!selectedEngine) {
            const preferred = ['tesseract', 'easyocr', 'paddleocr', 'trocr', 'doctr', 'surya'];
            const defaultEngine =
              preferred
                .map((name) => list.find((item) => item.name === name && item.available))
                .find(Boolean) ||
              list.find((item) => item.available) ||
              list[0];
            if (defaultEngine) {
              setSelectedEngine(defaultEngine.name);
            }
          }
        }
      } catch (error) {
        console.error('Failed to load engines:', error);
      } finally {
        setLoading(false);
      }
    };

    loadEngines();
  }, [setSelectedEngine]);

  if (loading) {
    return <div className="text-center text-gray-500">Loading engines...</div>;
  }

  const statusColor = (status: Engine['runtime_status']) => {
    if (status === 'READY') return 'text-green-700';
    if (status === 'LOADING' || status === 'INSTALLING') return 'text-amber-700';
    return 'text-red-700';
  };

  return (
    <div className="space-y-4">
      <h3 className="text-lg font-semibold text-gray-900">Select OCR Engine</h3>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {engines.map((engine) => (
          <motion.button
            key={engine.name}
            onClick={() => engine.available && setSelectedEngine(engine.name)}
            disabled={!engine.available}
            className={`p-4 rounded-lg border-2 transition-all ${
              selectedEngine === engine.name
                ? 'border-blue-500 bg-blue-50'
                : 'border-gray-200 bg-white hover:border-gray-300'
            } ${!engine.available ? 'opacity-60 cursor-not-allowed' : ''}`}
            whileHover={engine.available ? { scale: 1.02 } : undefined}
            whileTap={engine.available ? { scale: 0.98 } : undefined}
          >
            <div className="text-left">
              <h4 className="font-semibold text-gray-900">{engine.display_name}</h4>
              <p className={`text-xs mt-1 font-medium ${statusColor(engine.runtime_status)}`}>
                {engine.runtime_status}
              </p>
              {!engine.available && engine.reason && (
                <p className="text-xs text-red-600 mt-1">{engine.reason}</p>
              )}
              <p className="text-xs text-gray-600">Model: {engine.model_size_mb}MB</p>
              {engine.gpu_supported && (
                <p className="text-xs text-green-600 mt-1">GPU Supported</p>
              )}
              <p className="text-xs text-gray-600 mt-2">
                Languages: {engine.supported_languages.slice(0, 3).join(', ')}...
              </p>
            </div>
          </motion.button>
        ))}
      </div>
    </div>
  );
};
