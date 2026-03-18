import React from 'react';
import { Sparkles } from 'lucide-react';

export const AiTag: React.FC = () => {
  return (
    <span className="inline-flex items-center gap-1 px-2 py-0.5 bg-blue-100 text-blue-700 text-xs font-medium rounded-full">
      <Sparkles className="w-3 h-3" />
      AI
    </span>
  );
};