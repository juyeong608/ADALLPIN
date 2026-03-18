import React from 'react';
import { CheckCircle } from 'lucide-react';
import type { CognitiveOutput } from '../../../types';

interface CognitivePreviewProps {
  data: CognitiveOutput | null;
}

export const CognitivePreview: React.FC<CognitivePreviewProps> = ({ data }) => {
  if (!data) {
    return (
      <div className="text-sm text-gray-400">
        의도 분석 대기 중...
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* 원본 입력 */}
      <div>
        <div className="text-xs font-medium text-gray-500 mb-1">원본 입력</div>
        <div className="bg-white border border-gray-200 rounded-lg px-3 py-2 text-sm">
          {data.originalInput}
        </div>
      </div>

      {/* 오타 수정 */}
      {data.correctedInput && (
        <div>
          <div className="text-xs font-medium text-gray-500 mb-1 flex items-center gap-1">
            <CheckCircle className="w-3 h-3 text-green-500" />
            오타/표현 수정됨
          </div>
          <div className="bg-green-50 border border-green-200 rounded-lg px-3 py-2 text-sm">
            {data.correctedInput}
          </div>
        </div>
      )}

      {/* 의도 분석 결과 */}
      {data.intentAnalysis && (
        <div>
          <div className="text-xs font-medium text-gray-500 mb-2">의도 분석 결과</div>
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-3 space-y-2">
            <div className="flex items-center justify-between text-sm">
              <span className="text-gray-600">동작:</span>
              <span className="font-medium text-blue-700">{data.intentAnalysis.action || '-'}</span>
            </div>
            <div className="flex items-center justify-between text-sm">
              <span className="text-gray-600">대상:</span>
              <span className="font-medium text-blue-700">{data.intentAnalysis.target || '-'}</span>
            </div>
            {data.intentAnalysis.client && (
              <div className="flex items-center justify-between text-sm">
                <span className="text-gray-600">클라이언트:</span>
                <span className="font-medium text-blue-700">{data.intentAnalysis.client}</span>
              </div>
            )}
            {data.intentAnalysis.channel && (
              <div className="flex items-center justify-between text-sm">
                <span className="text-gray-600">채널:</span>
                <span className="font-medium text-blue-700">{data.intentAnalysis.channel}</span>
              </div>
            )}
          </div>
        </div>
      )}

      {/* 신뢰도 */}
      <div className="flex items-center justify-between">
        <span className="text-xs text-gray-500">분석 신뢰도</span>
        <div className="flex items-center gap-2">
          <div className="w-24 h-2 bg-gray-200 rounded-full overflow-hidden">
            <div
              className={`h-full ${
                data.confidence > 0.8 ? 'bg-green-500' :
                data.confidence > 0.6 ? 'bg-amber-500' : 'bg-red-500'
              }`}
              style={{ width: `${data.confidence * 100}%` }}
            />
          </div>
          <span className="text-xs font-medium">{(data.confidence * 100).toFixed(0)}%</span>
        </div>
      </div>
    </div>
  );
};