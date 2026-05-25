import React from 'react';
import { motion } from 'framer-motion';
import { ProgressBarAnimation } from '../animations';

interface ExtractionProgressProps {
  currentPage: number;
  totalPages: number;
  confidence: number;
  processingTime: number;
  gpuUsage: number;
}

export const ExtractionProgress: React.FC<ExtractionProgressProps> = ({
  currentPage,
  totalPages,
  confidence,
  processingTime,
  gpuUsage,
}) => {
  const progress = (currentPage / totalPages) * 100;
  const confidencePercent = confidence <= 1 ? confidence * 100 : confidence;

  return (
    <div className="space-y-4 p-6 bg-slate-900 rounded-lg border border-slate-700">
      <h3 className="text-lg font-semibold text-slate-100">OCR Progress</h3>

      {/* Progress Bar */}
      <div>
        <div className="flex justify-between text-sm text-slate-400 mb-2">
          <span>Overall Progress</span>
          <span>{Math.round(progress)}%</span>
        </div>
        <ProgressBarAnimation progress={progress} />
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-2 gap-4">
        <motion.div
          className="p-3 bg-slate-950 rounded border border-slate-800"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
        >
          <p className="text-xs text-slate-400">Page</p>
          <p className="text-xl font-bold text-sky-400">
            {currentPage} / {totalPages}
          </p>
        </motion.div>

        <motion.div
          className="p-3 bg-slate-950 rounded border border-slate-800"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
        >
          <p className="text-xs text-slate-400">Confidence</p>
          <p className="text-xl font-bold text-emerald-400">
            {confidencePercent.toFixed(1)}%
          </p>
        </motion.div>

        <motion.div
          className="p-3 bg-slate-950 rounded border border-slate-800"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
        >
          <p className="text-xs text-slate-400">Time Elapsed</p>
          <p className="text-lg font-bold text-violet-400">
            {processingTime.toFixed(1)}s
          </p>
        </motion.div>

        <motion.div
          className="p-3 bg-slate-950 rounded border border-slate-800"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
        >
          <p className="text-xs text-slate-400">GPU Usage</p>
          <p className="text-lg font-bold text-amber-400">
            {gpuUsage.toFixed(1)}%
          </p>
        </motion.div>
      </div>

      {/* Processing indicator */}
      <div className="flex items-center space-x-2 text-sm text-sky-400">
        <motion.div
          className="w-2 h-2 bg-sky-400 rounded-full"
          animate={{ scale: [1, 1.5, 1] }}
          transition={{ duration: 1.5, repeat: Infinity }}
        />
        <span>Processing page {currentPage}...</span>
      </div>
    </div>
  );
};
