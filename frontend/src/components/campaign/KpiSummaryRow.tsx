import React from 'react';
import { KpiCard } from '../common/KpiCard';
import { useSelector } from 'react-redux';
import { RootState } from '../../app/store';

export const KpiSummaryRow: React.FC = () => {
  const kpi = useSelector((state: RootState) => state.campaign.kpiSummary);

  return (
    <div className="grid grid-cols-4 gap-4 mb-6">
      <KpiCard
        label="통합 ROAS"
        value={`${kpi.roas}%`}
        trend={kpi.roasChange > 0 ? 'up' : 'down'}
        trendValue={`${Math.abs(kpi.roasChange)}%`}
        subText="목표 350% 달성"
        aiNote="AI 목표 대비 110%"
      />
      <KpiCard
        label="오늘 광고비 소진"
        value={`₩${kpi.spend.toLocaleString()}`}
        subText={`일예산 ₩${kpi.spendBudget.toLocaleString()}`}
        aiNote={`AI 예상: ${Math.round((kpi.spend / kpi.spendBudget) * 100)}% 마감`}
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
      />
    </div>
  );
};