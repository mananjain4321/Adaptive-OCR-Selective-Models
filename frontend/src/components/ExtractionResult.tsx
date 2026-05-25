import React from 'react';
import { motion } from 'framer-motion';

interface ExtractionResultProps {
  text: string;
  confidence: number;
  engine: string;
  processingTime: number;
  onExport?: () => void;
  onExportOriginal?: () => void;
  onExportTranslated?: () => void;
}

export const ExtractionResult: React.FC<ExtractionResultProps> = ({
  text,
  confidence,
  engine,
  processingTime,
  onExport,
  onExportOriginal,
  onExportTranslated,
}) => {
  const [copied, setCopied] = React.useState(false);
  const [editableText, setEditableText] = React.useState(text);
  const confidencePercent = confidence <= 1 ? confidence * 100 : confidence;

  React.useEffect(() => {
    setEditableText(text);
  }, [text]);

  const handleCopy = async () => {
    await navigator.clipboard.writeText(editableText);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <motion.div
      className="space-y-4 p-6 bg-slate-900 rounded-lg border border-slate-700"
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
    >
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-semibold text-slate-100">Extraction Results</h3>
        <div className="flex space-x-2">
          <button
            onClick={handleCopy}
            className="px-3 py-2 text-sm bg-slate-800 text-slate-200 rounded hover:bg-slate-700"
          >
            {copied ? 'Copied' : 'Copy'}
          </button>
          {onExport && (
            <button
              onClick={onExport}
              className="px-3 py-2 text-sm bg-sky-500 text-slate-950 rounded hover:bg-sky-400"
            >
              Export DOCX
            </button>
          )}
          {onExportOriginal && (
            <button
              onClick={onExportOriginal}
              className="px-3 py-2 text-sm bg-slate-800 text-slate-200 rounded hover:bg-slate-700"
            >
              Original DOCX
            </button>
          )}
          {onExportTranslated && (
            <button
              onClick={onExportTranslated}
              className="px-3 py-2 text-sm bg-emerald-500 text-slate-950 rounded hover:bg-emerald-400"
            >
              Translated DOCX
            </button>
          )}
        </div>
      </div>

      <div className="grid grid-cols-3 gap-4 p-3 bg-slate-950 rounded border border-slate-800">
        <div>
          <p className="text-xs text-slate-400">Engine</p>
          <p className="text-sm font-semibold text-slate-100">{engine}</p>
        </div>
        <div>
          <p className="text-xs text-slate-400">Confidence</p>
          <p className="text-sm font-semibold text-emerald-400">{confidencePercent.toFixed(1)}%</p>
        </div>
        <div>
          <p className="text-xs text-slate-400">Processing Time</p>
          <p className="text-sm font-semibold text-slate-100">{processingTime.toFixed(2)}s</p>
        </div>
      </div>

      <div>
        <label className="block text-sm font-semibold text-slate-100 mb-2">Extracted Text</label>
        <textarea
          value={editableText}
          onChange={(e) => setEditableText(e.target.value)}
          className="w-full h-64 p-3 border border-slate-700 bg-slate-950 rounded font-mono text-sm text-slate-200 focus:outline-none focus:border-sky-500"
          placeholder="Extracted text will appear here..."
        />
      </div>
    </motion.div>
  );
};
