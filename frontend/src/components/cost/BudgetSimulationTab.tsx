import React, { useState } from 'react';
import { useDispatch } from 'react-redux';
import { MOCK_BUDGET_SIMULATION } from '../../constants/mock';
import { TrendingUp, TrendingDown, Target } from 'lucide-react';

export const BudgetSimulationTab: React.FC = () => {
  const dispatch = useDispatch();
  const [allocations, setAllocations] = useState(MOCK_BUDGET_SIMULATION.allocations);
  const [predicted, setPredicted] = useState(MOCK_BUDGET_SIMULATION.predicted);

  const handleSliderChange = (channel: string, value: number) => {
    const newAllocations = allocations.map(a =>
      a.channel === channel ? { ...a, simulatedPct: value } : a
    );

    // 합계가 100%가 되도록 조정
    const total = newAllocations.reduce((sum, a) => sum + a.simulatedPct, 0);
    if (total > 100) {
      const diff = total - 100;
      const otherChannels = newAllocations.filter(a => a.channel !== channel);
      const adjustPerChannel = diff / otherChannels.length;

      newAllocations.forEach(a => {
        if (a.channel !== channel) {
          a.simulatedPct = Math.max(0, a.simulatedPct - adjustPerChannel);
        }
      });
    }

    setAllocations(newAllocations);

    // 예측값 재계산 (시뮬레이션)
    const googleChange = newAllocations.find(a => a.channel === 'google')!.simulatedPct -
                         MOCK_BUDGET_SIMULATION.allocations.find(a => a.channel === 'google')!.currentPct;
    const metaChange = newAllocations.find(a => a.channel === 'meta')!.simulatedPct -
                       MOCK_BUDGET_SIMULATION.allocations.find(a => a.channel === 'meta')!.currentPct;

    setPredicted({
      roas: 4.2 + (googleChange * 0.02) + (metaChange * 0.015),
      roasDelta: 0.3 + (googleChange * 0.02) + (metaChange * 0.015),
      conversions: 847 + Math.round(googleChange * 3) + Math.round(metaChange * 2),
      conversionsDelta: 73 + Math.round(googleChange * 3) + Math.round(metaChange * 2),
      cpa: 13200 - Math.round(googleChange * 50) - Math.round(metaChange * 30),
      cpaDelta: -1100 - Math.round(googleChange * 50) - Math.round(metaChange * 30),
    });
  };

  const getChannelColor = (channel: string) => {
    switch (channel) {
      case 'naver': return 'text-green-600';
      case 'kakao': return 'text-yellow-600';
      case 'meta': return 'text-blue-600';
      case 'google': return 'text-blue-700';
      default: return 'text-gray-600';
    }
  };

  const handleApplySimulation = () => {
    // HITL 항목 추가 시뮬레이션
    console.log('예산 재배분 HITL 승인 요청', {
      allocations,
      predicted
    });
    // 실제로는 dispatch(addHitlItem(...)) 호출
  };

  return (
    <div className="space-y-6">
      <h3 className="text-lg font-semibold">예산 재배치 시뮬레이션</h3>

      {/* 채널별 슬라이더 */}
      <div className="space-y-4">
        {allocations.map(allocation => {
          const change = allocation.simulatedPct - allocation.currentPct;
          return (
            <div key={allocation.channel} className="space-y-2">
              <div className="flex items-center justify-between">
                <span className={`font-medium capitalize ${getChannelColor(allocation.channel)}`}>
                  {allocation.channel === 'naver' ? '네이버' :
                   allocation.channel === 'kakao' ? '카카오' :
                   allocation.channel === 'meta' ? '메타' : '구글'}
                </span>
                <div className="flex items-center gap-3">
                  <span className="text-sm text-gray-500">{allocation.currentPct}%</span>
                  <span className="text-sm">→</span>
                  <span className={`text-sm font-semibold ${
                    change > 0 ? 'text-green-600' : change < 0 ? 'text-red-600' : 'text-gray-600'
                  }`}>
                    {allocation.simulatedPct}%
                  </span>
                  {change !== 0 && (
                    <span className={`text-xs ${change > 0 ? 'text-green-600' : 'text-red-600'}`}>
                      ({change > 0 ? '+' : ''}{change}%)
                    </span>
                  )}
                </div>
              </div>
              <div className="flex items-center gap-4">
                <input
                  type="range"
                  min="0"
                  max="50"
                  value={allocation.simulatedPct}
                  onChange={(e) => handleSliderChange(allocation.channel, Number(e.target.value))}
                  className="flex-1 h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer"
                  style={{
                    background: `linear-gradient(to right, #4F46E5 0%, #4F46E5 ${allocation.simulatedPct * 2}%, #E5E7EB ${allocation.simulatedPct * 2}%, #E5E7EB 100%)`
                  }}
                />
                <span className="text-sm font-medium w-12 text-right">
                  {allocation.simulatedPct}%
                </span>
              </div>
            </div>
          );
        })}
      </div>

      {/* 합계 확인 */}
      <div className="p-3 bg-gray-50 rounded-lg">
        <div className="flex justify-between items-center">
          <span className="text-sm text-gray-600">예산 합계</span>
          <span className={`font-semibold ${
            allocations.reduce((sum, a) => sum + a.simulatedPct, 0) === 100
              ? 'text-green-600'
              : 'text-red-600'
          }`}>
            {allocations.reduce((sum, a) => sum + a.simulatedPct, 0)}%
          </span>
        </div>
      </div>

      {/* 예측 결과 카드 */}
      <div className="grid grid-cols-3 gap-4">
        <div className="p-4 bg-white border border-gray-200 rounded-lg">
          <div className="flex items-center gap-2 mb-2">
            <TrendingUp className="w-4 h-4 text-indigo-600" />
            <h4 className="font-medium text-sm">예상 ROAS</h4>
          </div>
          <p className="text-2xl font-bold">{predicted.roas.toFixed(1)}x</p>
          <p className={`text-sm mt-1 ${predicted.roasDelta > 0 ? 'text-green-600' : 'text-red-600'}`}>
            {predicted.roasDelta > 0 ? '+' : ''}{predicted.roasDelta.toFixed(1)}x
          </p>
        </div>

        <div className="p-4 bg-white border border-gray-200 rounded-lg">
          <div className="flex items-center gap-2 mb-2">
            <Target className="w-4 h-4 text-indigo-600" />
            <h4 className="font-medium text-sm">예상 전환수</h4>
          </div>
          <p className="text-2xl font-bold">{predicted.conversions}건</p>
          <p className={`text-sm mt-1 ${predicted.conversionsDelta > 0 ? 'text-green-600' : 'text-red-600'}`}>
            {predicted.conversionsDelta > 0 ? '+' : ''}{predicted.conversionsDelta}건
          </p>
        </div>

        <div className="p-4 bg-white border border-gray-200 rounded-lg">
          <div className="flex items-center gap-2 mb-2">
            <TrendingDown className="w-4 h-4 text-indigo-600" />
            <h4 className="font-medium text-sm">예상 CPA</h4>
          </div>
          <p className="text-2xl font-bold">₩{predicted.cpa.toLocaleString()}</p>
          <p className={`text-sm mt-1 ${predicted.cpaDelta < 0 ? 'text-green-600' : 'text-red-600'}`}>
            {predicted.cpaDelta > 0 ? '+' : ''}₩{predicted.cpaDelta.toLocaleString()}
          </p>
        </div>
      </div>

      {/* AI 권고 사항 */}
      <div className="p-4 bg-blue-50 border border-blue-200 rounded-lg">
        <p className="text-sm text-blue-800">
          <strong>AI 권고:</strong> 구글과 메타 채널의 예산을 증액하고 네이버와 카카오를 감축하면
          ROAS {predicted.roasDelta.toFixed(1)}x 개선과 전환 {predicted.conversionsDelta}건 증가가 예상됩니다.
        </p>
      </div>

      {/* 액션 버튼 */}
      <div className="flex gap-3">
        <button
          onClick={handleApplySimulation}
          className="flex-1 bg-indigo-600 text-white py-2.5 rounded-lg font-medium hover:bg-indigo-700 transition-colors"
        >
          시뮬레이션 결과 승인 요청 (HITL)
        </button>
        <button
          onClick={() => {
            setAllocations(MOCK_BUDGET_SIMULATION.allocations);
            setPredicted(MOCK_BUDGET_SIMULATION.predicted);
          }}
          className="px-6 py-2.5 bg-gray-200 text-gray-700 rounded-lg font-medium hover:bg-gray-300 transition-colors"
        >
          초기화
        </button>
      </div>
    </div>
  );
};