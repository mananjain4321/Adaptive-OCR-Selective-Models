import React, { useState, useEffect } from 'react';
import { getOCREngines } from '../services/api';
import { useAppStore } from '../store/appStore';
import { GlassSkeleton } from './GlassSkeleton';
import { Gauge, Languages } from 'lucide-react';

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
          const allowed = new Set([
            'paddleocr',
            'tesseract',
            'easyocr',
            'rapidocr',
            'trocr',
            'mmocr',
            'nougat',
            'surya',
            'doctr',
            'kerasocr',
          ]);
          const list: Engine[] = (response.engines || []).filter((e: Engine) => allowed.has(e.name));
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

  const selected = engines.find((e) => e.name === selectedEngine) || null;

  return (
    <div className="space-y-4">
      <h3 className="text-lg font-semibold text-slate-100">Select OCR Engine</h3>
      <div className="space-y-3">
        <select
          value={selectedEngine || ''}
          onChange={(e) => setSelectedEngine(e.target.value)}
          className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 outline-none ring-cyan-400 focus:ring-1"
        >
          {engines.map((engine) => (
            <option key={engine.name} value={engine.name}>
              {engine.display_name} ({engine.runtime_status})
            </option>
          ))}
        </select>

        {selected && (
          <div className="rounded-xl border border-slate-700 bg-slate-950/70 p-3">
            <div className="flex items-center justify-between">
              <h4 className="font-semibold text-slate-100">{selected.display_name}</h4>
              <p className={`text-xs font-semibold ${statusColor(selected.runtime_status)}`}>{selected.runtime_status}</p>
            </div>
            <p className={`mt-1 text-xs ${selected.gpu_supported ? 'text-cyan-300' : 'text-amber-300'}`}>
              {selected.gpu_supported ? 'GPU enabled when available' : 'CPU optimized'}
            </p>
            <div className="mt-2 flex items-center gap-1 text-xs text-slate-400">
              <Languages className="h-3.5 w-3.5" />
              {(selected.supported_languages || []).join(', ') || 'n/a'}
            </div>
            <div className="mt-1 flex items-center gap-1 text-xs text-slate-400">
              <Gauge className="h-3.5 w-3.5" />
              Model: {selected.model_size_mb}MB
            </div>
            {!selected.available && selected.reason && (
              <p className="mt-2 text-xs text-rose-400">{selected.reason}</p>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
