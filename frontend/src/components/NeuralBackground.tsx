import React from 'react';

export const NeuralBackground: React.FC = () => {
  return (
    <div className="pointer-events-none absolute inset-0 overflow-hidden" aria-hidden>
      <div className="absolute inset-0 bg-[#020617]" />
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_20%_18%,rgba(56,189,248,0.2),transparent_36%),radial-gradient(circle_at_82%_78%,rgba(14,116,144,0.18),transparent_42%)]" />
      <div className="absolute inset-0 opacity-35 [background-image:linear-gradient(rgba(125,211,252,0.15)_1px,transparent_1px),linear-gradient(90deg,rgba(125,211,252,0.15)_1px,transparent_1px)] [background-size:64px_64px]" />
      <div className="absolute -left-24 top-20 h-56 w-56 rounded-full bg-cyan-400/10 blur-3xl" />
      <div className="absolute right-12 top-1/3 h-72 w-72 rounded-full bg-sky-400/10 blur-3xl" />
      <div className="absolute bottom-8 left-1/3 h-64 w-64 rounded-full bg-blue-500/10 blur-3xl" />
    </div>
  );
};

