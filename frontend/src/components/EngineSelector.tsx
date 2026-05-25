import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { getOCREngines } from '../services/api';
import { useAppStore } from '../store/appStore';
import { GlassSkeleton } from './GlassSkeleton';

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
    return (
      <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3">
        <GlassSkeleton className="h-28" />
        <GlassSkeleton className="h-28" />
        <GlassSkeleton className="h-28" />
      </div>
    );
  }

  const statusColor = (status: Engine['runtime_status']) => {
    if (status === 'READY') return 'text-emerald-400';
    if (status === 'LOADING' || status === 'INSTALLING') return 'text-amber-400';
    return 'text-rose-400';
  };

  return (
    <div className="space-y-4">
      <h3 className="text-lg font-semibold text-slate-100">Select OCR Engine</h3>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {engines.map((engine) => (
          <motion.button
            key={engine.name}
            onClick={() => engine.available && setSelectedEngine(engine.name)}
            disabled={!engine.available}
            className={`p-4 rounded-md border transition-all duration-300 ${
              selectedEngine === engine.name
                ? 'border-cyan-400 bg-slate-900 shadow-[0_0_0_1px_rgba(34,211,238,0.15),0_12px_34px_rgba(14,116,144,0.35)]'
                : 'border-slate-700 bg-slate-950/70 hover:border-slate-500 hover:shadow-[0_12px_30px_rgba(15,23,42,0.6)]'
            } ${!engine.available ? 'opacity-60 cursor-not-allowed' : ''}`}
            whileHover={engine.available ? { y: -3, scale: 1.01 } : undefined}
            whileTap={engine.available ? { scale: 0.99 } : undefined}
          >
            <div className="text-left">
              <h4 className="font-semibold text-slate-100">{engine.display_name}</h4>
              <p className={`text-xs mt-1 font-medium ${statusColor(engine.runtime_status)}`}>
                {engine.runtime_status}
              </p>
              {!engine.available && engine.reason && (
                <p className="text-xs text-rose-400 mt-1">{engine.reason}</p>
              )}
              <p className="text-xs text-slate-400">Model: {engine.model_size_mb}MB</p>
              {engine.gpu_supported && (
                <p className="text-xs text-emerald-400 mt-1">GPU Supported</p>
              )}
              <p className="text-xs text-slate-400 mt-2">
                Languages: {engine.supported_languages.slice(0, 3).join(', ')}...
              </p>
            </div>
          </motion.button>
        ))}
      </div>
    </div>
  );
};
