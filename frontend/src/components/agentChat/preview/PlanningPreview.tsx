import React from 'react';
import { Users, Clock, AlertCircle } from 'lucide-react';
import type { PlanningOutput } from '../../../types';

interface PlanningPreviewProps {
  data: PlanningOutput | null;
}

export const PlanningPreview: React.FC<PlanningPreviewProps> = ({ data }) => {
  if (!data) {
    return (
      <div className="text-sm text-gray-400">
        계획 수립 대기 중...
      </div>
    );
  }

  const getExecutionTypeColor = (type: string) => {
    switch (type) {
      case 'sequential':
        return 'bg-blue-100 text-blue-700';
      case 'parallel':
        return 'bg-green-100 text-green-700';
      case 'swarm':
        return 'bg-purple-100 text-purple-700';
      default:
        return 'bg-gray-100 text-gray-700';
    }
  };

  const getExecutionTypeLabel = (type: string) => {
    switch (type) {
      case 'sequential':
        return '직렬 실행';
      case 'parallel':
        return '병렬 실행';
      case 'swarm':
        return '스웜 실행';
      default:
        return type;
    }
  };

  return (
    <div className="space-y-4">
      {/* 선택된 에이전트 */}
      {data.selectedAgents && data.selectedAgents.length > 0 && (
        <div>
          <div className="text-xs font-medium text-gray-500 mb-2 flex items-center gap-1">
            <Users className="w-3 h-3" />
            선택된 에이전트
          </div>
          <div className="flex flex-wrap gap-2">
            {data.selectedAgents.map((agent, index) => (
              <span
                key={index}
                className="px-2 py-1 bg-gray-100 text-gray-700 text-xs font-medium rounded"
              >
                {agent}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* 실행 계획 */}
      {data.executionPlan && (
        <div>
          <div className="text-xs font-medium text-gray-500 mb-2 flex items-center justify-between">
            <span>실행 계획</span>
            <span className={`px-2 py-0.5 text-xs font-medium rounded ${
              getExecutionTypeColor(data.executionPlan.type)
            }`}>
              {getExecutionTypeLabel(data.executionPlan.type)}
            </span>
          </div>
          <div className="bg-green-50 border border-green-200 rounded-lg p-3 space-y-2">
            {data.executionPlan.steps && data.executionPlan.steps.map((step, index) => (
              <div key={index} className="flex items-start gap-2">
                <span className="w-5 h-5 bg-green-600 text-white text-xs rounded-full flex items-center justify-center flex-shrink-0 mt-0.5">
                  {index + 1}
                </span>
                <span className="text-sm text-gray-700">{step}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* HITL 필요 단계 */}
      {data.hitlRequired && data.hitlRequired.length > 0 && (
        <div>
          <div className="text-xs font-medium text-gray-500 mb-2 flex items-center gap-1">
            <AlertCircle className="w-3 h-3 text-amber-500" />
            사용자 확인 필요 단계
          </div>
          <div className="bg-amber-50 border border-amber-200 rounded-lg p-3">
            <div className="flex flex-wrap gap-2">
              {data.hitlRequired.map((step, index) => (
                <span
                  key={index}
                  className="px-2 py-1 bg-amber-100 text-amber-700 text-xs font-medium rounded"
                >
                  {step}
                </span>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* 예상 소요시간 */}
      <div className="flex items-center justify-between bg-gray-50 rounded-lg px-3 py-2">
        <div className="flex items-center gap-2 text-sm text-gray-600">
          <Clock className="w-4 h-4" />
          예상 소요시간
        </div>
        <span className="text-sm font-medium">{data.estimatedTime}</span>
      </div>
    </div>
  );
};