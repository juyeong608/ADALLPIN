import React from 'react';
import { TrendingUp, TrendingDown, Minus } from 'lucide-react';
import { AiTag } from './AiTag';

interface KpiCardProps {
  label: string;
  value: string | number;
  subText?: string;
  trend?: 'up' | 'down' | 'neutral';
  trendValue?: string;
  aiNote?: string;
  aiTooltip?: string;
  className?: string;
}

export const KpiCard: React.FC<KpiCardProps> = ({
  label,
  value,
  subText,
  trend,
  trendValue,
  aiNote,
  aiTooltip,
  className,
}) => {
  const TrendIcon = trend === 'up' ? TrendingUp : trend === 'down' ? TrendingDown : Minus;
  const trendColor = trend === 'up' ? 'text-success' : trend === 'down' ? 'text-danger' : 'text-muted-foreground';

  return (
    <div className={`bg-white rounded-lg shadow p-4 border border-gray-200 ${className || ''}`}>
      <div className="flex items-center justify-between mb-2">
        <p className="text-sm text-gray-600">{label}</p>
        {aiNote && <AiTag tooltip={aiTooltip} />}
      </div>
      <div className="flex items-baseline gap-2 mb-1">
        <h3 className="text-2xl font-bold text-gray-900">
          {typeof value === 'number' ? value.toLocaleString() : value}
        </h3>
        {trend && trendValue && (
          <div className={`flex items-center ${trendColor}`}>
            <TrendIcon className="w-4 h-4" />
            <span className="text-sm font-medium ml-1">{trendValue}</span>
          </div>
        )}
      </div>
      {subText && <p className="text-sm text-muted-foreground">{subText}</p>}
      {aiNote && <p className="text-xs text-luminous-blue mt-2">{aiNote}</p>}
    </div>
  );
};