import React from 'react';
import { motion } from 'framer-motion';
import { CheckCircle2, Circle, Loader2, XCircle } from 'lucide-react';

type JobState = 'idle' | 'processing' | 'completed' | 'error';

interface StatusTimelineProps {
  status: JobState;
}

const steps = ['Uploaded', 'Queued', 'Extracting', 'Exported'];

export const StatusTimeline: React.FC<StatusTimelineProps> = ({ status }) => {
  const activeIndex = status === 'idle' ? 1 : status === 'processing' ? 2 : status === 'completed' ? 3 : 2;

  return (
    <div className="rounded-md border border-slate-800 bg-slate-900/70 p-4">
      <h3 className="mb-3 text-sm font-semibold text-slate-200">Extraction Timeline</h3>
      <div className="space-y-3">
        {steps.map((label, idx) => {
          const done = idx < activeIndex;
          const active = idx === activeIndex && status !== 'completed' && status !== 'error';
          const failed = status === 'error' && idx === activeIndex;
          return (
            <div key={label} className="flex items-center gap-3">
              <div className="w-5">
                {failed ? (
                  <XCircle className="h-4 w-4 text-rose-400" />
                ) : done ? (
                  <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                ) : active ? (
                  <motion.div
                    animate={{ rotate: 360 }}
                    transition={{ duration: 1, ease: 'linear', repeat: Infinity }}
                  >
                    <Loader2 className="h-4 w-4 text-sky-400" />
                  </motion.div>
                ) : (
                  <Circle className="h-4 w-4 text-slate-500" />
                )}
              </div>
              <p className={`text-sm ${done || active ? 'text-slate-200' : 'text-slate-500'}`}>{label}</p>
            </div>
          );
        })}
      </div>
    </div>
  );
};

