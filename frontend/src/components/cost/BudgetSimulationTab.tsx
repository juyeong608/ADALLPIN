import React, { useState, useEffect } from 'react';
import { useSelector } from 'react-redux';
import { RootState } from '../../app/store';
import { TrendingUp, TrendingDown, Target } from 'lucide-react';

export const BudgetSimulationTab: React.FC = () => {
  const clientData = useSelector((state: RootState) => state.client.currentClientData);
  const budgetSimulation = clientData?.budgetSimulation || {
    allocations: [],
    predicted: {
      roas: 0,
      roasDelta: 0,
      conversions: 0,
      conversionsDelta: 0,
      cpa: 0,
      cpaDelta: 0,
    }
  };

  const [allocations, setAllocations] = useState(budgetSimulation.allocations);
  const [predicted, setPredicted] = useState(budgetSimulation.predicted);

  // 클라이언트 변경 시 데이터 업데이트
  useEffect(() => {
    if (clientData?.budgetSimulation) {
      setAllocations(clientData.budgetSimulation.allocations);
      setPredicted(clientData.budgetSimulation.predicted);
    }
  }, [clientData]);

  const handleSliderChange = (channel: string, value: number) => {
    // 소수점 1자리로 반올림
    const roundedValue = Math.round(value * 10) / 10;

    const newAllocations = allocations.map(a =>
      a.channel === channel ? { ...a, simulatedPct: roundedValue } : a
    );

    // 합계가 100%가 되도록 조정
    const total = newAllocations.reduce((sum, a) => sum + a.simulatedPct, 0);
    if (total > 100) {
      const diff = total - 100;
      const otherChannels = newAllocations.filter(a => a.channel !== channel);
      const adjustPerChannel = diff / otherChannels.length;

      newAllocations.forEach(a => {
        if (a.channel !== channel) {
          a.simulatedPct = Math.max(0, Math.round((a.simulatedPct - adjustPerChannel) * 10) / 10);
        }
      });
    }

    setAllocations(newAllocations);

    // 예측값 재계산 (시뮬레이션)
    const googleChange = newAllocations.find(a => a.channel === 'google')!.simulatedPct -
                         budgetSimulation.allocations.find((a: any) => a.channel === 'google')!.currentPct;
    const metaChange = newAllocations.find(a => a.channel === 'meta')!.simulatedPct -
                       budgetSimulation.allocations.find((a: any) => a.channel === 'meta')!.currentPct;

    setPredicted({
      roas: Math.round((4.2 + (googleChange * 0.02) + (metaChange * 0.015)) * 10) / 10,
      roasDelta: Math.round((0.3 + (googleChange * 0.02) + (metaChange * 0.015)) * 10) / 10,
      conversions: 847 + Math.round(googleChange * 3) + Math.round(metaChange * 2),
      conversionsDelta: 73 + Math.round(googleChange * 3) + Math.round(metaChange * 2),
      cpa: 13200 - Math.round(googleChange * 50) - Math.round(metaChange * 30),
      cpaDelta: -1100 - Math.round(googleChange * 50) - Math.round(metaChange * 30),
    });
  };

  const getChannelColor = (channel: string) => {
    switch (channel) {
      case 'naver': return 'text-success-dark';
      case 'kakao': return 'text-yellow-600';
      case 'meta': return 'text-accent';
      case 'google': return 'text-accent';
      default: return 'text-gray-600';
    }
  };

  const handleApplySimulation = () => {
    // HITL 항목 추가 시뮬레이션
    console.log('예산 재배분 승인 요청', {
      allocations,
      predicted
    });
    // 실제로는 dispatch(addHitlItem(...)) 호출
  };

  return (
    <div className="space-y-6">
      {/* 2열 레이아웃: 왼쪽 슬라이더, 오른쪽 예측 지표 */}
      <div className="flex gap-6">
        {/* 왼쪽: 채널별 슬라이더 */}
        <div className="flex-1 space-y-4">
          {allocations.map(allocation => {
            const change = Math.round((allocation.simulatedPct - allocation.currentPct) * 10) / 10;
            return (
              <div key={allocation.channel} className="space-y-2">
                <div className="flex items-center justify-between">
                  <span className={`font-medium capitalize ${getChannelColor(allocation.channel)}`}>
                    {allocation.channel === 'naver' ? '네이버' :
                     allocation.channel === 'kakao' ? '카카오' :
                     allocation.channel === 'meta' ? '메타' : '구글'}
                  </span>
                  <div className="flex items-center gap-3">
                    <span className="text-sm text-gray-500">{allocation.currentPct.toFixed(1)}%</span>
                    <span className="text-sm">→</span>
                    <span className={`text-sm font-semibold ${
                      change > 0 ? 'text-success-dark' : change < 0 ? 'text-danger' : 'text-gray-600'
                    }`}>
                      {allocation.simulatedPct.toFixed(1)}%
                    </span>
                    {change !== 0 && (
                      <span className={`text-xs ${change > 0 ? 'text-success-dark' : 'text-danger'}`}>
                        ({change > 0 ? '+' : ''}{change.toFixed(1)}%)
                      </span>
                    )}
                  </div>
                </div>
                <div className="flex items-center gap-4">
                  <input
                    type="range"
                    min="0"
                    max="50"
                    step="0.1"
                    value={allocation.simulatedPct}
                    onChange={(e) => handleSliderChange(allocation.channel, Number(e.target.value))}
                    className="flex-1 h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer"
                    style={{
                      background: `linear-gradient(to right, #4a90d9 0%, #4a90d9 ${allocation.simulatedPct * 2}%, #E5E7EB ${allocation.simulatedPct * 2}%, #E5E7EB 100%)`
                    }}
                  />
                  <span className="text-sm font-medium w-12 text-right">
                    {allocation.simulatedPct.toFixed(1)}%
                  </span>
                </div>
              </div>
            );
          })}

          {/* 예산 합계 */}
          <div className="p-3 bg-gray-50 rounded-lg">
            <div className="flex justify-between items-center">
              <span className="text-sm text-gray-600">예산 합계</span>
              <span className={`font-semibold ${
                Math.round(allocations.reduce((sum, a) => sum + a.simulatedPct, 0) * 10) / 10 === 100
                  ? 'text-success'
                  : 'text-danger'
              }`}>
                {(allocations.reduce((sum, a) => sum + a.simulatedPct, 0)).toFixed(1)}%
              </span>
            </div>
          </div>
        </div>

        {/* 오른쪽: 예측 지표 + 버튼 */}
        <div className="w-80 space-y-3">
          {/* 예상 ROAS */}
          <div className="p-3 bg-white border border-gray-200 rounded-lg">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <TrendingUp className="w-4 h-4 text-accent" />
                <h4 className="font-medium text-sm">예상 ROAS</h4>
              </div>
              <div className="text-right">
                <p className="text-xl font-bold">{predicted.roas.toFixed(1)}x</p>
                <p className={`text-xs ${predicted.roasDelta > 0 ? 'text-success-dark' : 'text-danger'}`}>
                  {predicted.roasDelta > 0 ? '+' : ''}{predicted.roasDelta.toFixed(1)}x
                </p>
              </div>
            </div>
          </div>

          {/* 예상 전환수 */}
          <div className="p-3 bg-white border border-gray-200 rounded-lg">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Target className="w-4 h-4 text-accent" />
                <h4 className="font-medium text-sm">예상 전환수</h4>
              </div>
              <div className="text-right">
                <p className="text-xl font-bold">{predicted.conversions}건</p>
                <p className={`text-xs ${predicted.conversionsDelta > 0 ? 'text-success-dark' : 'text-danger'}`}>
                  {predicted.conversionsDelta > 0 ? '+' : ''}{predicted.conversionsDelta}건
                </p>
              </div>
            </div>
          </div>

          {/* 예상 CPA */}
          <div className="p-3 bg-white border border-gray-200 rounded-lg">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <TrendingDown className="w-4 h-4 text-accent" />
                <h4 className="font-medium text-sm">예상 CPA</h4>
              </div>
              <div className="text-right">
                <p className="text-xl font-bold">₩{predicted.cpa.toLocaleString()}</p>
                <p className={`text-xs ${predicted.cpaDelta < 0 ? 'text-success-dark' : 'text-danger'}`}>
                  {predicted.cpaDelta > 0 ? '+' : ''}₩{predicted.cpaDelta.toLocaleString()}
                </p>
              </div>
            </div>
          </div>

          {/* 액션 버튼 */}
          <div className="flex gap-2">
            <button
              onClick={handleApplySimulation}
              className="flex-1 px-4 py-2.5 bg-accent text-white rounded-lg font-medium hover:bg-accent/90 transition-colors text-sm"
            >
              승인 요청
            </button>
            <button
              onClick={() => {
                setAllocations(budgetSimulation.allocations);
                setPredicted(budgetSimulation.predicted);
              }}
              className="flex-1 px-4 py-2.5 bg-gray-200 text-gray-700 rounded-lg font-medium hover:bg-gray-300 transition-colors text-sm"
            >
              초기화
            </button>
          </div>
        </div>
      </div>

      {/* AI 권고 사항 */}
      <div className="p-4 bg-info-bg border border-info rounded-lg">
        <p className="text-sm text-accent">
          <strong>AI 권고:</strong> 구글과 메타 채널의 예산을 증액하고 네이버와 카카오를 감축하면
          ROAS {predicted.roasDelta.toFixed(1)}x 개선과 전환 {predicted.conversionsDelta}건 증가가 예상됩니다.
        </p>
      </div>
    </div>
  );
};