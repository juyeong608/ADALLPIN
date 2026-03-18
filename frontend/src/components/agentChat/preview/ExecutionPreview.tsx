import React from 'react';
import { CheckCircle, Loader2, Circle, XCircle } from 'lucide-react';
import type { ExecutionOutput, ExecutionStep } from '../../../types';

interface ExecutionPreviewProps {
  data: ExecutionOutput | null;
}

export const ExecutionPreview: React.FC<ExecutionPreviewProps> = ({ data }) => {
  if (!data) {
    return (
      <div className="text-sm text-gray-400">
        실행 대기 중...
      </div>
    );
  }

  const getStepIcon = (status: ExecutionStep['status']) => {
    switch (status) {
      case 'completed':
        return <CheckCircle className="w-4 h-4 text-green-500" />;
      case 'running':
        return <Loader2 className="w-4 h-4 text-blue-500 animate-spin" />;
      case 'error':
        return <XCircle className="w-4 h-4 text-red-500" />;
      default:
        return <Circle className="w-4 h-4 text-gray-300" />;
    }
  };

  const getStepBgColor = (status: ExecutionStep['status']) => {
    switch (status) {
      case 'completed':
        return 'bg-green-50 border-green-200';
      case 'running':
        return 'bg-blue-50 border-blue-300 animate-pulse';
      case 'error':
        return 'bg-red-50 border-red-200';
      default:
        return 'bg-gray-50 border-gray-200';
    }
  };

  const steps = data.steps ? Object.entries(data.steps) : [];
  const progress = data.totalSteps > 0 ? (steps.filter(([_, step]) => step.status === 'completed').length / data.totalSteps) * 100 : 0;

  return (
    <div className="space-y-4">
      {/* 진행률 */}
      <div>
        <div className="flex items-center justify-between text-xs font-medium text-gray-500 mb-2">
          <span>전체 진행률</span>
          <span>{steps.filter(([_, step]) => step.status === 'completed').length} / {data.totalSteps || 0}</span>
        </div>
        <div className="w-full h-2 bg-gray-200 rounded-full overflow-hidden">
          <div
            className="h-full bg-gradient-to-r from-blue-400 to-blue-600 transition-all duration-500"
            style={{ width: `${progress}%` }}
          />
        </div>
      </div>

      {/* 단계별 실행 상황 */}
      <div className="space-y-2">
        {steps.map(([key, step]) => (
          <div
            key={key}
            className={`border rounded-lg p-3 transition-all ${getStepBgColor(step.status)}`}
          >
            <div className="flex items-start gap-3">
              {getStepIcon(step.status)}
              <div className="flex-1 min-w-0">
                <div className="font-medium text-sm mb-1">{step.name}</div>
                {step.result && (
                  <div className="text-xs text-gray-600">
                    {typeof step.result === 'string' ? (
                      step.result
                    ) : Array.isArray(step.result) ? (
                      <div className="flex flex-wrap gap-1 mt-1">
                        {step.result.map((item, i) => (
                          <span key={i} className="px-2 py-0.5 bg-white/70 rounded">
                            {item}
                          </span>
                        ))}
                      </div>
                    ) : (
                      <pre className="bg-white/70 p-2 rounded mt-1 overflow-x-auto">
                        {JSON.stringify(step.result, null, 2)}
                      </pre>
                    )}
                  </div>
                )}
                {step.status === 'running' && (
                  <div className="text-xs text-blue-600 mt-1">실행 중...</div>
                )}
                {step.status === 'error' && (
                  <div className="text-xs text-red-600 mt-1">오류 발생</div>
                )}
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* 실시간 로그 (실행 중인 단계) */}
      {steps.find(([_, step]) => step.status === 'running') && (
        <div className="bg-gray-900 text-green-400 rounded-lg p-3 font-mono text-xs">
          <div className="opacity-60 mb-1">[RUNNING] {steps.find(([_, step]) => step.status === 'running')?.[1].name}</div>
          <div className="animate-pulse">처리 중...</div>
        </div>
      )}
    </div>
  );
};