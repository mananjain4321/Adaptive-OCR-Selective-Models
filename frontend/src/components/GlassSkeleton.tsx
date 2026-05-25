import React from 'react';

export const GlassSkeleton: React.FC<{ className?: string }> = ({ className }) => {
  return (
    <div className={`relative overflow-hidden rounded-md border border-slate-800 bg-slate-900/70 ${className || ''}`}>
      <div className="h-full w-full animate-pulse bg-slate-800/70" />
      <div className="absolute inset-0 -translate-x-full animate-[shimmer_1.8s_infinite] bg-gradient-to-r from-transparent via-slate-300/10 to-transparent" />
    </div>
  );
};

