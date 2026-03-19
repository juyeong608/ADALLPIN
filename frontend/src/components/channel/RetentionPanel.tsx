import React from 'react';
import { ChannelPerformance } from '../../types';
import { ProgressBar } from '../common/ProgressBar';
import { TrendingUp, Users } from 'lucide-react';

interface RetentionPanelProps {
  channels: ChannelPerformance[];
}

export const RetentionPanel: React.FC<RetentionPanelProps> = ({ channels }) => {
  // channels가 undefined인 경우 빈 배열로 처리
  const safeChannels = channels || [];

  const getRetentionColor = (value: number): 'green' | 'amber' | 'red' => {
    if (value >= 40) return 'green';
    if (value >= 25) return 'amber';
    return 'red';
  };

  const channelNames = {
    naver: '네이버',
    kakao: '카카오',
    meta: '메타',
    google: '구글'
  };

  const channelColors = {
    naver: 'bg-green-500',
    kakao: 'bg-yellow-500',
    meta: 'bg-blue-500',
    google: 'bg-blue-700'
  };

  // 데이터가 없으면 로딩 또는 빈 상태 표시
  if (!safeChannels || safeChannels.length === 0) {
    return (
      <div className="bg-white rounded-lg shadow border border-gray-200 p-6">
        <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
          <Users className="w-5 h-5" />
          리텐션 & LTV 분석
        </h3>
        <p className="text-gray-500">채널 데이터를 불러오는 중...</p>
      </div>
    );
  }

  // visitRetention과 purchaseRetention이 없는 경우 기본값 설정
  const channelsWithRetention = safeChannels.map(ch => ({
    ...ch,
    visitRetention: ch.visitRetention || 0,
    purchaseRetention: ch.purchaseRetention || 0
  }));

  return (
    <div className="bg-white rounded-lg shadow border border-gray-200 p-6">
      <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
        <Users className="w-5 h-5" />
        리텐션 & LTV 분석
      </h3>

      {/* 리텐션 지표 요약 */}
      <div className="grid grid-cols-2 gap-4 mb-6">
        <div className="p-4 bg-gray-50 rounded-lg">
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm text-gray-600">평균 방문 리텐션</span>
            <TrendingUp className="w-4 h-4 text-gray-400" />
          </div>
          <p className="text-2xl font-bold text-gray-900">
            {Math.round(channelsWithRetention.reduce((sum, ch) => sum + ch.visitRetention, 0) / channelsWithRetention.length)}%
          </p>
          <p className="text-xs text-gray-500 mt-1">클릭 → 재방문 비율</p>
        </div>

        <div className="p-4 bg-gray-50 rounded-lg">
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm text-gray-600">평균 구매 리텐션</span>
            <TrendingUp className="w-4 h-4 text-gray-400" />
          </div>
          <p className="text-2xl font-bold text-gray-900">
            {Math.round(channelsWithRetention.reduce((sum, ch) => sum + ch.purchaseRetention, 0) / channelsWithRetention.length)}%
          </p>
          <p className="text-xs text-gray-500 mt-1">구매 → 재구매 비율</p>
        </div>
      </div>

      {/* 채널별 리텐션 상세 */}
      <div className="space-y-4">
        <h4 className="text-sm font-semibold text-gray-700">채널별 리텐션</h4>

        {channelsWithRetention.map(channel => (
          <div key={channel.channel} className="space-y-3 pb-3 border-b border-gray-100 last:border-0">
            <div className="flex items-center gap-2">
              <div className={`w-3 h-3 rounded-full ${channelColors[channel.channel]}`} />
              <span className="font-medium text-sm">{channelNames[channel.channel]}</span>
            </div>

            {/* 방문 리텐션 */}
            <div className="space-y-1">
              <div className="flex justify-between items-center text-sm">
                <span className="text-gray-600">방문 리텐션</span>
                <span className={`font-semibold ${
                  channel.visitRetention >= 40 ? 'text-green-600' :
                  channel.visitRetention >= 25 ? 'text-amber-600' : 'text-red-600'
                }`}>
                  {channel.visitRetention}%
                </span>
              </div>
              <ProgressBar
                value={channel.visitRetention}
                color={getRetentionColor(channel.visitRetention)}
                height="sm"
              />
            </div>

            {/* 구매 리텐션 */}
            <div className="space-y-1">
              <div className="flex justify-between items-center text-sm">
                <span className="text-gray-600">구매 리텐션</span>
                <span className={`font-semibold ${
                  channel.purchaseRetention >= 20 ? 'text-green-600' :
                  channel.purchaseRetention >= 10 ? 'text-amber-600' : 'text-red-600'
                }`}>
                  {channel.purchaseRetention}%
                </span>
              </div>
              <ProgressBar
                value={channel.purchaseRetention * 2}
                color={channel.purchaseRetention >= 20 ? 'green' : channel.purchaseRetention >= 10 ? 'amber' : 'red'}
                height="sm"
              />
            </div>
          </div>
        ))}
      </div>

      {/* AI 인사이트 */}
      <div className="mt-6 p-4 bg-blue-50 border border-blue-200 rounded-lg">
        <div className="flex items-start gap-2">
          <div className="w-1 h-1 bg-blue-600 rounded-full mt-2" />
          <div className="flex-1">
            <p className="text-sm text-blue-800">
              <strong>AI 분석:</strong> 구글 채널의 구매 리텐션(28%)이 가장 높아 LTV 기여도가 큽니다.
              네이버는 방문 리텐션(41%)이 우수하나 구매 전환 개선이 필요합니다.
            </p>
            <div className="mt-2 inline-flex items-center gap-1 px-2 py-1 bg-blue-100 text-blue-700 rounded text-xs font-medium">
              LTV 최적화 제안 →
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
