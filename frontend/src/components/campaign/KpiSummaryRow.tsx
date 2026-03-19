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
        label="마케팅 효율 (MER)"
        value={kpi.mer.toFixed(1)}
        subText="총매출 / 총광고비"
        trend={kpi.merChange >= 0 ? 'up' : 'down'}
        trendValue={`${kpi.merChange > 0 ? '+' : ''}${kpi.merChange.toFixed(1)}`}
        aiNote="ROAS 단일 지표 대비 간접 효과 포함한 전체 효율 지표"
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