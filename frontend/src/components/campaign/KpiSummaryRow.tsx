import React from 'react';
import { KpiCard } from '../common/KpiCard';
import { useSelector } from 'react-redux';
import { RootState } from '../../app/store';

export const KpiSummaryRow: React.FC = () => {
  const clientData = useSelector((state: RootState) => state.client.currentClientData);
  const kpi = clientData?.kpi || {
    roas: 0,
    roasChange: 0,
    spend: 0,
    spendBudget: 0,
    conversions: 0,
    cpa: 0,
    monthlyAchievement: 0,
    monthlyPrediction: 0,
    campaignDays: 0,
    campaignStage: 'learning' as const,
  };

  return (
    <div className="grid grid-cols-3 gap-4 mb-6">
      <KpiCard
        label="통합 ROAS"
        value={`${kpi.roas}%`}
        trend={kpi.roasChange > 0 ? 'up' : 'down'}
        trendValue={`${Math.abs(kpi.roasChange)}%`}
        subText="목표 350% 달성"
        aiNote="AI 목표 대비 110%"
        aiTooltip="AI가 최근 7일 ROAS 추이와 계절성 패턴을 분석한 예측값입니다"
      />
      <KpiCard
        label="오늘 전환 수"
        value={kpi.conversions}
        subText={`CPA ₩${kpi.cpa.toLocaleString()}`}
        trend="up"
        trendValue="목표 달성"
      />
      <KpiCard
        label="월 KPI 달성 예측"
        value={`${kpi.monthlyAchievement}%`}
        subText="17/31일 경과"
        aiNote={`현 페이스 유지 시 ${kpi.monthlyPrediction}% 달성`}
        aiTooltip="AI가 현재까지의 성과와 잔여 기간을 고려하여 계산한 월말 예측값입니다"
      />
    </div>
  );
};