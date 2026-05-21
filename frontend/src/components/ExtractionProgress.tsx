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

  return (
    <div className="space-y-4 p-6 bg-gradient-to-br from-blue-50 to-purple-50 rounded-lg border border-blue-200">
      <h3 className="text-lg font-semibold text-gray-900">OCR Progress</h3>

      {/* Progress Bar */}
      <div>
        <div className="flex justify-between text-sm text-gray-600 mb-2">
          <span>Overall Progress</span>
          <span>{Math.round(progress)}%</span>
        </div>
        <ProgressBarAnimation progress={progress} />
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-2 gap-4">
        <motion.div
          className="p-3 bg-white rounded border border-gray-200"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
        >
          <p className="text-xs text-gray-600">Page</p>
          <p className="text-xl font-bold text-blue-600">
            {currentPage} / {totalPages}
          </p>
        </motion.div>

        <motion.div
          className="p-3 bg-white rounded border border-gray-200"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
        >
          <p className="text-xs text-gray-600">Confidence</p>
          <p className="text-xl font-bold text-green-600">
            {(confidence * 100).toFixed(1)}%
          </p>
        </motion.div>

        <motion.div
          className="p-3 bg-white rounded border border-gray-200"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
        >
          <p className="text-xs text-gray-600">Time Elapsed</p>
          <p className="text-lg font-bold text-purple-600">
            {processingTime.toFixed(1)}s
          </p>
        </motion.div>

        <motion.div
          className="p-3 bg-white rounded border border-gray-200"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
        >
          <p className="text-xs text-gray-600">GPU Usage</p>
          <p className="text-lg font-bold text-orange-600">
            {gpuUsage.toFixed(1)}%
          </p>
        </motion.div>
      </div>

      {/* Processing indicator */}
      <div className="flex items-center space-x-2 text-sm text-blue-600">
        <motion.div
          className="w-2 h-2 bg-blue-600 rounded-full"
          animate={{ scale: [1, 1.5, 1] }}
          transition={{ duration: 1.5, repeat: Infinity }}
        />
        <span>Processing page {currentPage}...</span>
      </div>
    </div>
  );
};
