import React from 'react';
import { useSelector, useDispatch } from 'react-redux';
import { RootState } from '../app/store';
import { setSelectedChannel, setSelectedPeriod } from '../features/channel/channelSlice';
import {
  BarChart, Bar, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend,
  ResponsiveContainer, ReferenceLine
} from 'recharts';
import FunnelChart from '../components/channel/FunnelChart';
import { RetentionPanel } from '../components/channel/RetentionPanel';

export const ChannelAnalysis: React.FC = () => {
  const dispatch = useDispatch();
  const { selectedChannel, selectedPeriod, chartData, budgetReallocationSuggestion, channels: channelPerformance } =
    useSelector((state: RootState) => state.channel);

  const channels = ['all', 'naver', 'kakao', 'meta', 'google'] as const;
  const periods = ['today', '7days', '14days', '30days'] as const;

  const channelLabels = {
    all: '전체 통합',
    naver: '네이버',
    kakao: '카카오',
    meta: '메타',
    google: '구글',
  };

  const periodLabels = {
    today: '오늘',
    '7days': '7일',
    '14days': '14일',
    '30days': '30일',
  };

  return (
    <div className="p-6">
      {/* 상단 탭 & 기간 선택 */}
      <div className="flex justify-between items-center mb-6">
        <div className="flex gap-1 bg-white rounded-lg shadow border border-gray-200 p-1">
          {channels.map(channel => (
            <button
              key={channel}
              onClick={() => dispatch(setSelectedChannel(channel))}
              className={`px-4 py-2 rounded-md text-sm font-medium transition-colors ${
                selectedChannel === channel
                  ? 'bg-blue-600 text-white'
                  : 'text-gray-600 hover:bg-gray-100'
              }`}
            >
              {channelLabels[channel]}
            </button>
          ))}
        </div>

        <div className="flex gap-2">
          {periods.map(period => (
            <button
              key={period}
              onClick={() => dispatch(setSelectedPeriod(period))}
              className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                selectedPeriod === period
                  ? 'bg-gray-900 text-white'
                  : 'bg-white text-gray-600 border border-gray-300 hover:bg-gray-50'
              }`}
            >
              {periodLabels[period]}
            </button>
          ))}
          <button className="px-4 py-2 bg-white text-gray-600 border border-gray-300 rounded-lg text-sm hover:bg-gray-50">
            직접 설정
          </button>
        </div>
      </div>

      {/* 차트 영역 */}
      <div className="grid grid-cols-2 gap-6 mb-6">
        <div className="bg-white rounded-lg shadow border border-gray-200 p-6">
          <h3 className="text-lg font-semibold mb-4">ROAS 일별 추이</h3>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={chartData} margin={{ top: 5, right: 30, left: 20, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
              <XAxis
                dataKey="date"
                tick={{ fontSize: 12 }}
                axisLine={{ stroke: '#9CA3AF' }}
              />
              <YAxis
                tick={{ fontSize: 12 }}
                axisLine={{ stroke: '#9CA3AF' }}
                label={{ value: 'ROAS (%)', angle: -90, position: 'insideLeft', style: { fontSize: 12 } }}
              />
              <Tooltip
                contentStyle={{ backgroundColor: 'rgba(255, 255, 255, 0.95)', border: '1px solid #E5E7EB', borderRadius: '8px' }}
                formatter={(value: any) => [`${value}%`, 'ROAS']}
              />
              <Legend wrapperStyle={{ fontSize: '12px' }} />
              <Bar dataKey="roas" fill="#3B82F6" radius={[4, 4, 0, 0]} />
              <ReferenceLine
                y={350}
                stroke="#10B981"
                strokeDasharray="5 5"
                strokeWidth={2}
                label={{ value: "목표 350%", position: "right", style: { fontSize: 11, fill: '#10B981' } }}
              />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="bg-white rounded-lg shadow border border-gray-200 p-6">
          <h3 className="text-lg font-semibold mb-4">CTR/CPA 일별 추이</h3>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={chartData} margin={{ top: 5, right: 30, left: 20, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
              <XAxis
                dataKey="date"
                tick={{ fontSize: 12 }}
                axisLine={{ stroke: '#9CA3AF' }}
              />
              <YAxis
                yAxisId="left"
                domain={[0, 6]}
                tick={{ fontSize: 12 }}
                axisLine={{ stroke: '#9CA3AF' }}
                label={{ value: 'CTR (%)', angle: -90, position: 'insideLeft', style: { fontSize: 12 } }}
              />
              <YAxis
                yAxisId="right"
                orientation="right"
                domain={[6000, 10000]}
                tick={{ fontSize: 12 }}
                axisLine={{ stroke: '#9CA3AF' }}
                label={{ value: 'CPA (₩)', angle: 90, position: 'insideRight', style: { fontSize: 12 } }}
              />
              <Tooltip
                contentStyle={{ backgroundColor: 'rgba(255, 255, 255, 0.95)', border: '1px solid #E5E7EB', borderRadius: '8px' }}
                formatter={(value: any, name: any) => {
                  if (name === 'CTR (%)') return [`${value}%`, 'CTR'];
                  return [`₩${value.toLocaleString()}`, 'CPA'];
                }}
              />
              <Legend wrapperStyle={{ fontSize: '12px' }} />
              <Line
                yAxisId="left"
                type="monotone"
                dataKey="ctr"
                stroke="#10B981"
                strokeWidth={2}
                dot={{ fill: '#10B981', r: 4 }}
                activeDot={{ r: 6 }}
                name="CTR (%)"
              />
              <Line
                yAxisId="right"
                type="monotone"
                dataKey="cpa"
                stroke="#EF4444"
                strokeWidth={2}
                dot={{ fill: '#EF4444', r: 4 }}
                activeDot={{ r: 6 }}
                name="CPA (₩)"
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* 하단 분석 패널들 - 3분할 레이아웃 */}
      <div className="grid grid-cols-3 gap-6">
        {/* 좌측: AI 진단 & 예산 재배분 통합 박스 */}
        <div className="bg-white rounded-lg shadow border border-gray-200">
          {/* AI 원인 진단 섹션 */}
          <div className="p-6 border-b border-gray-200">
            <h3 className="text-lg font-semibold mb-4">AI 원인 진단</h3>
            <div className="space-y-3">
              <div className="flex items-start gap-3">
                <span className="flex-shrink-0 w-6 h-6 bg-red-600 text-white rounded-full flex items-center justify-center text-xs font-bold">
                  1
                </span>
                <div>
                  <p className="font-semibold text-sm">소재 피로도 증가</p>
                  <p className="text-xs text-gray-600 mt-1">Freq 4.7 초과, CTR 42% 하락</p>
                  <p className="text-xs font-semibold text-red-600 mt-1">기여도 45%</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <span className="flex-shrink-0 w-6 h-6 bg-amber-500 text-white rounded-full flex items-center justify-center text-xs font-bold">
                  2
                </span>
                <div>
                  <p className="font-semibold text-sm">경쟁 강도 상승</p>
                  <p className="text-xs text-gray-600 mt-1">동일 타겟 입찰가 +28%</p>
                  <p className="text-xs font-semibold text-amber-600 mt-1">기여도 30%</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <span className="flex-shrink-0 w-6 h-6 bg-green-600 text-white rounded-full flex items-center justify-center text-xs font-bold">
                  3
                </span>
                <div>
                  <p className="font-semibold text-sm">랜딩 페이지 이슈</p>
                  <p className="text-xs text-gray-600 mt-1">모바일 로딩 속도 3.2초 → 5.1초</p>
                  <p className="text-xs font-semibold text-green-600 mt-1">기여도 25%</p>
                </div>
              </div>
            </div>
          </div>

          {/* AI 예산 재배분 섹션 */}
          <div className="p-6">
            <h3 className="text-lg font-semibold mb-4">AI 예산 재배분 제안</h3>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <p className="text-xs text-gray-500 mb-2 font-semibold">현재</p>
                <div className="space-y-2">
                  <div className="flex justify-between items-center">
                    <span className="text-sm">네이버</span>
                    <span className="text-sm font-medium">₩800K</span>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-sm">카카오</span>
                    <span className="text-sm font-medium">₩600K</span>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-sm">메타</span>
                    <span className="text-sm font-medium">₩800K</span>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-sm">구글</span>
                    <span className="text-sm font-medium">₩300K</span>
                  </div>
                </div>
              </div>
              <div>
                <p className="text-xs text-gray-500 mb-2 font-semibold">AI 추천</p>
                <div className="space-y-2">
                  <div className="flex justify-between items-center">
                    <span className="text-sm">네이버</span>
                    <span className="text-sm font-medium">₩800K</span>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-sm">카카오</span>
                    <span className="text-sm font-medium">₩600K</span>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-sm">메타</span>
                    <span className="text-sm font-medium text-red-600">₩650K (-150K)</span>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-sm">구글</span>
                    <span className="text-sm font-medium text-green-600">₩450K (+150K)</span>
                  </div>
                </div>
              </div>
            </div>
            <div className="mt-4 p-3 bg-green-50 border border-green-200 rounded">
              <p className="text-xs text-green-800 font-medium">
                예상 효과: {budgetReallocationSuggestion.expectedImpact}
              </p>
            </div>
            <button className="w-full mt-4 bg-blue-600 text-white py-2 rounded-lg text-sm font-medium hover:bg-blue-700 transition-colors">
              승인 → 자동 적용
            </button>
          </div>
        </div>

        {/* 중앙: 전환 퍼널 */}
        <FunnelChart />

        {/* 우측: 리텐션 분석 */}
        <RetentionPanel channels={channelPerformance} />
      </div>
    </div>
  );
};