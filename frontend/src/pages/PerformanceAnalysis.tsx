import React from 'react';
import { useSelector } from 'react-redux';
import { RootState } from '../app/store';
import { CampaignStageBanner } from '../components/performance/CampaignStageBanner';
import { KpiCard } from '../components/common/KpiCard';
import { AlertCircle } from 'lucide-react';
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, Legend, ResponsiveContainer, ReferenceLine
} from 'recharts';

export const PerformanceAnalysis: React.FC = () => {
  const { kpiSummary: kpi } = useSelector((state: RootState) => state.campaign);
  const { chartData } = useSelector((state: RootState) => state.channel);

  // 캠페인 단계별 설정
  const STAGE_CONFIG: Record<string, {
    highlightMetrics: string[];
    deferMetrics: string[];
  }> = {
    learning: {
      highlightMetrics: ['budgetRate', 'impressions'],
      deferMetrics: ['roas', 'cpa', 'conversions'],
    },
    mature: {
      highlightMetrics: ['roas', 'ctr'],
      deferMetrics: [],
    },
    optimizing: {
      highlightMetrics: ['cpa', 'roas'],
      deferMetrics: [],
    },
  };

  const currentStageConfig = STAGE_CONFIG[kpi.campaignStage] || STAGE_CONFIG.learning;

  const isHighlighted = (metric: string) =>
    currentStageConfig.highlightMetrics.includes(metric);

  const isDeferred = (metric: string) =>
    currentStageConfig.deferMetrics.includes(metric);

  return (
    <div className="p-6">
      {/* 캠페인 단계 배너 */}
      <CampaignStageBanner
        stage={kpi.campaignStage}
        campaignDays={kpi.campaignDays}
      />

      {/* KPI 카드 */}
      <div className="grid grid-cols-4 gap-4 mb-6">
        <div className={`${isHighlighted('roas') ? 'ring-2 ring-indigo-500' : ''} rounded-lg`}>
          <KpiCard
            label="통합 ROAS"
            value={`${kpi.roas}%`}
            subText={isDeferred('roas') ? `${7 - kpi.campaignDays}일 후 신뢰 가능` : undefined}
            trend={kpi.roasChange >= 0 ? 'up' : 'down'}
            trendValue={`${kpi.roasChange > 0 ? '+' : ''}${kpi.roasChange}%`}
            aiNote="AI 목표 대비 +10%"
          />
        </div>

        <div className={`${isHighlighted('budgetRate') ? 'ring-2 ring-indigo-500' : ''} rounded-lg`}>
          <KpiCard
            label="예산 소진율"
            value={`${Math.round((kpi.spend / kpi.spendBudget) * 100)}%`}
            subText={`₩${(kpi.spend / 1000).toFixed(0)}K / ₩${(kpi.spendBudget / 1000).toFixed(0)}K`}
            trend="neutral"
            aiNote="일 예산 정상 소진"
          />
        </div>

        <div className={`${isHighlighted('conversions') ? 'ring-2 ring-indigo-500' : ''} rounded-lg`}>
          <KpiCard
            label="오늘 전환 수"
            value={kpi.conversions}
            subText={isDeferred('conversions') ? `${7 - kpi.campaignDays}일 후 신뢰 가능` : `CPA ₩${kpi.cpa.toLocaleString()}`}
            trend="up"
            trendValue="+12건"
            aiNote="목표 달성"
          />
        </div>

        <div className={`${isHighlighted('cpa') ? 'ring-2 ring-indigo-500' : ''} rounded-lg`}>
          <KpiCard
            label="평균 CPA"
            value={`₩${kpi.cpa.toLocaleString()}`}
            subText={isDeferred('cpa') ? `${7 - kpi.campaignDays}일 후 신뢰 가능` : '목표 CPA ₩10,000'}
            trend="up"
            trendValue="-₩1,336"
            aiNote="효율 개선 중"
          />
        </div>
      </div>

      {/* 차트 영역 */}
      <div className="grid grid-cols-2 gap-6 mb-6">
        {/* ROAS 추이 차트 */}
        <div className="bg-white rounded-lg shadow border border-gray-200 p-6">
          <h3 className="text-lg font-semibold mb-4">ROAS 일별 추이</h3>
          {isDeferred('roas') && (
            <div className="mb-4 p-3 bg-amber-50 border border-amber-200 rounded-lg">
              <p className="text-sm text-amber-800 flex items-center gap-2">
                <AlertCircle className="w-4 h-4" />
                학습기 데이터입니다. {7 - kpi.campaignDays}일 후 안정화됩니다.
              </p>
            </div>
          )}
          <ResponsiveContainer width="100%" height={250}>
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
              <XAxis dataKey="date" stroke="#6B7280" fontSize={12} />
              <YAxis stroke="#6B7280" fontSize={12} />
              <Tooltip />
              <ReferenceLine y={350} stroke="#10B981" strokeDasharray="5 5" label="목표" />
              <Line type="monotone" dataKey="roas" stroke="#4F46E5" strokeWidth={2} dot={{ r: 4 }} />
            </LineChart>
          </ResponsiveContainer>
        </div>

        {/* CTR/CVR 차트 */}
        <div className="bg-white rounded-lg shadow border border-gray-200 p-6">
          <h3 className="text-lg font-semibold mb-4">CTR/CPA 일별 추이</h3>
          {isDeferred('ctr') && (
            <div className="mb-4 p-3 bg-amber-50 border border-amber-200 rounded-lg">
              <p className="text-sm text-amber-800 flex items-center gap-2">
                <AlertCircle className="w-4 h-4" />
                학습기 데이터입니다. {7 - kpi.campaignDays}일 후 안정화됩니다.
              </p>
            </div>
          )}
          <ResponsiveContainer width="100%" height={250}>
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
              <XAxis dataKey="date" stroke="#6B7280" fontSize={12} />
              <YAxis stroke="#6B7280" fontSize={12} />
              <Tooltip />
              <Line type="monotone" dataKey="ctr" stroke="#10B981" strokeWidth={2} name="CTR (%)" />
              <Line type="monotone" dataKey="cpa" stroke="#EF4444" strokeWidth={2} name="CPA (₩)" yAxisId="right" />
              <YAxis yAxisId="right" orientation="right" stroke="#6B7280" fontSize={12} />
              <Legend />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* 채널별 성과 테이블 */}
      <div className="bg-white rounded-lg shadow border border-gray-200">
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
              <tr className="border-b border-gray-100">
                <td className="px-6 py-4">
                  <span className="inline-flex items-center gap-2">
                    <span className="w-2 h-2 bg-green-500 rounded-full" />
                    네이버
                  </span>
                </td>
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
                <td className="px-6 py-4">
                  <span className="inline-flex items-center gap-2">
                    <span className="w-2 h-2 bg-yellow-500 rounded-full" />
                    카카오
                  </span>
                </td>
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
                <td className="px-6 py-4">
                  <span className="inline-flex items-center gap-2">
                    <span className="w-2 h-2 bg-blue-500 rounded-full" />
                    메타
                  </span>
                </td>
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
                <td className="px-6 py-4">
                  <span className="inline-flex items-center gap-2">
                    <span className="w-2 h-2 bg-blue-700 rounded-full" />
                    구글
                  </span>
                </td>
                <td className="px-6 py-4 text-right">156,234</td>
                <td className="px-6 py-4 text-right">7,968</td>
                <td className="px-6 py-4 text-right">5.1%</td>
                <td className="px-6 py-4 text-right">34</td>
                <td className="px-6 py-4 text-right">4.1%</td>
                <td className="px-6 py-4 text-right">₩240,000</td>
                <td className="px-6 py-4 text-right text-green-600 font-semibold">510%</td>
                <td className="px-6 py-4 text-right">₩5,800</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};