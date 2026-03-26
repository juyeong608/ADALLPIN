import { useSelector, useDispatch } from 'react-redux';
import { RootState } from '../app/store';
import { setSelectedChannel, setSelectedPeriod } from '../features/channel/channelSlice';
import {
  BarChart, Bar, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend,
  ResponsiveContainer, ReferenceLine
} from 'recharts';
import FunnelChart from '../components/channel/FunnelChart';
import { RetentionPanel } from '../components/channel/RetentionPanel';
import { AlertCircle } from 'lucide-react';

export const ChannelAnalysis: React.FC = () => {
  const dispatch = useDispatch();
  const { selectedChannel, selectedPeriod } =
    useSelector((state: RootState) => state.channel);
  const clientData = useSelector((state: RootState) => state.client.currentClientData);

  const chartData = clientData?.chartData || [];
  const channelPerformance = clientData?.channels || [];

  // 성과분석에서 가져온 데이터
  const kpi = clientData?.kpi || {
    campaignStage: 'learning' as const,
    campaignDays: 3,
  };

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
      {/* 학습기 상태 배너 - 간소화 */}
      {kpi.campaignStage === 'learning' && (
        <div className="mb-4 p-2 bg-amber-50 border border-amber-200 rounded-lg">
          <p className="text-sm text-amber-800 flex items-center justify-center gap-2">
            <AlertCircle className="w-4 h-4" />
            <strong>학습기 {kpi.campaignDays}일차</strong> · 데이터 수집 중 ({7 - kpi.campaignDays}일 후 최적화 완료 예상)
          </p>
        </div>
      )}

      {/* 상단 탭 & 기간 선택 */}
      <div className="flex justify-between items-center mb-6">
        <div className="flex gap-1 bg-white rounded-lg shadow border border-gray-200 p-1">
          {channels.map(channel => (
            <button
              key={channel}
              onClick={() => dispatch(setSelectedChannel(channel))}
              className={`px-4 py-2 rounded-md text-sm font-medium transition-colors ${
                selectedChannel === channel
                  ? 'bg-accent text-white'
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
          <ResponsiveContainer width="100%" height={250}>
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
              <Bar dataKey="roas" fill="#4a90d9" radius={[4, 4, 0, 0]} />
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
          <ResponsiveContainer width="100%" height={250}>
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

      {/* 채널별 성과 테이블 */}
      <div className="bg-white rounded-lg shadow border border-gray-200 mb-6">
        <div className="px-6 py-4 border-b border-gray-200">
          <h3 className="text-lg font-semibold">채널별 성과</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-gray-200">
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">채널</th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">노출수</th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">클릭수</th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">CTR</th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">전환수</th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">CVR</th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">광고비</th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">ROAS</th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">CPA</th>
              </tr>
            </thead>
            <tbody>
              {clientData?.channelDetails?.map((detail) => {
                const channelNames = {
                  naver: '네이버',
                  kakao: '카카오',
                  meta: '메타',
                  google: '구글'
                };

                return (
                  <tr key={detail.channel} className="border-b border-gray-100">
                    <td className="px-6 py-4">
                      {channelNames[detail.channel as keyof typeof channelNames]}
                    </td>
                    <td className="px-6 py-4 text-right">{detail.impressions.toLocaleString()}</td>
                    <td className="px-6 py-4 text-right">{detail.clicks.toLocaleString()}</td>
                    <td className="px-6 py-4 text-right">{detail.ctr}%</td>
                    <td className="px-6 py-4 text-right">{detail.conversions.toLocaleString()}</td>
                    <td className="px-6 py-4 text-right">{detail.cvr}%</td>
                    <td className="px-6 py-4 text-right">₩{detail.spend.toLocaleString()}</td>
                    <td className={`px-6 py-4 text-right font-semibold ${
                      detail.roas >= 400 ? 'text-green-600' : detail.roas >= 300 ? 'text-amber-600' : 'text-red-600'
                    }`}>
                      {detail.roas}%
                    </td>
                    <td className="px-6 py-4 text-right">₩{detail.cpa.toLocaleString()}</td>
                  </tr>
                );
              }) || (
                // 기본 데이터
                <>
                  <tr className="border-b border-gray-100">
                    <td className="px-6 py-4">네이버</td>
                    <td className="px-6 py-4 text-right">524,123</td>
                    <td className="px-6 py-4 text-right">16,772</td>
                    <td className="px-6 py-4 text-right">3.2%</td>
                    <td className="px-6 py-4 text-right">134</td>
                    <td className="px-6 py-4 text-right">3.2%</td>
                    <td className="px-6 py-4 text-right">₩780,000</td>
                    <td className="px-6 py-4 text-right text-green-600 font-semibold">421%</td>
                    <td className="px-6 py-4 text-right">₩7,100</td>
                  </tr>
                  <tr className="border-b border-gray-100">
                    <td className="px-6 py-4">카카오</td>
                    <td className="px-6 py-4 text-right">412,456</td>
                    <td className="px-6 py-4 text-right">8,661</td>
                    <td className="px-6 py-4 text-right">2.1%</td>
                    <td className="px-6 py-4 text-right">45</td>
                    <td className="px-6 py-4 text-right">1.9%</td>
                    <td className="px-6 py-4 text-right">₩510,000</td>
                    <td className="px-6 py-4 text-right text-amber-600">298%</td>
                    <td className="px-6 py-4 text-right">₩11,400</td>
                  </tr>
                  <tr className="border-b border-gray-100">
                    <td className="px-6 py-4">메타</td>
                    <td className="px-6 py-4 text-right">892,134</td>
                    <td className="px-6 py-4 text-right">12,490</td>
                    <td className="px-6 py-4 text-right">1.4%</td>
                    <td className="px-6 py-4 text-right">34</td>
                    <td className="px-6 py-4 text-right">1.1%</td>
                    <td className="px-6 py-4 text-right">₩610,000</td>
                    <td className="px-6 py-4 text-right text-red-600">201%</td>
                    <td className="px-6 py-4 text-right">₩18,200</td>
                  </tr>
                  <tr className="border-b border-gray-100">
                    <td className="px-6 py-4">구글</td>
                    <td className="px-6 py-4 text-right">156,234</td>
                    <td className="px-6 py-4 text-right">7,968</td>
                    <td className="px-6 py-4 text-right">5.1%</td>
                    <td className="px-6 py-4 text-right">34</td>
                    <td className="px-6 py-4 text-right">4.1%</td>
                    <td className="px-6 py-4 text-right">₩240,000</td>
                    <td className="px-6 py-4 text-right text-green-600 font-semibold">510%</td>
                    <td className="px-6 py-4 text-right">₩5,800</td>
                  </tr>
                </>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* 전환 퍼널과 방문 리텐션 분석 - 2열 레이아웃 */}
      <div className="grid grid-cols-2 gap-6">
        {/* 전환 퍼널 */}
        <FunnelChart />

        {/* 방문 리텐션 분석 */}
        <RetentionPanel channels={channelPerformance} />
      </div>
    </div>
  );
};