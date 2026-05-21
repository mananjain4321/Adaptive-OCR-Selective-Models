import React from 'react';
import { motion } from 'framer-motion';

interface ExtractionResultProps {
  text: string;
  confidence: number;
  engine: string;
  processingTime: number;
  onExport?: () => void;
}

export const ExtractionResult: React.FC<ExtractionResultProps> = ({
  text,
  confidence,
  engine,
  processingTime,
  onExport,
}) => {
  const [copied, setCopied] = React.useState(false);
  const [editableText, setEditableText] = React.useState(text);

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
      className="space-y-4 p-6 bg-white rounded-lg border border-gray-200"
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
    >
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-semibold text-gray-900">Extraction Results</h3>
        <div className="flex space-x-2">
          <button
            onClick={handleCopy}
            className="px-3 py-2 text-sm bg-gray-100 text-gray-900 rounded hover:bg-gray-200"
          >
            {copied ? 'Copied' : 'Copy'}
          </button>
          {onExport && (
            <button
              onClick={onExport}
              className="px-3 py-2 text-sm bg-blue-600 text-white rounded hover:bg-blue-700"
            >
              Export to DOCX
            </button>
          )}
        </div>
      </div>

      <div className="grid grid-cols-3 gap-4 p-3 bg-gray-50 rounded">
        <div>
          <p className="text-xs text-gray-600">Engine</p>
          <p className="text-sm font-semibold text-gray-900">{engine}</p>
        </div>
        <div>
          <p className="text-xs text-gray-600">Confidence</p>
          <p className="text-sm font-semibold text-green-600">{(confidence * 100).toFixed(1)}%</p>
        </div>
        <div>
          <p className="text-xs text-gray-600">Processing Time</p>
          <p className="text-sm font-semibold text-gray-900">{processingTime.toFixed(2)}s</p>
        </div>
      </div>

      <div>
        <label className="block text-sm font-semibold text-gray-900 mb-2">Extracted Text</label>
        <textarea
          value={editableText}
          onChange={(e) => setEditableText(e.target.value)}
          className="w-full h-64 p-3 border border-gray-300 rounded font-mono text-sm focus:outline-none focus:border-blue-500"
          placeholder="Extracted text will appear here..."
        />
      </div>
    </motion.div>
  );
};
