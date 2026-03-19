import React from 'react';
import { useSelector, useDispatch } from 'react-redux';
import { RootState } from '../app/store';
import { Badge } from '../components/common/Badge';
import { ProgressBar } from '../components/common/ProgressBar';
import { CreativeOptimizePanel } from '../components/creative/CreativeOptimizePanel';
import { AlertTriangle } from 'lucide-react';
import { setSelectedCreative } from '../features/creative/creativeSlice';

export const CreativeAnalysis: React.FC = () => {
  const dispatch = useDispatch();
  const { creatives, abTestResults, selectedCreativeId } = useSelector((state: RootState) => state.creative);

  const selectedCreative = creatives.find(c => c.id === selectedCreativeId) || null;

  const getFrequencyColor = (freq: number) => {
    if (freq < 2) return 'text-green-600';
    if (freq < 3.5) return 'text-amber-600';
    return 'text-red-600';
  };

  const getStatusBadgeVariant = (status: string) => {
    switch (status) {
      case 'winner': return 'success';
      case 'monitoring': return 'warning';
      case 'replace': return 'danger';
      default: return 'gray';
    }
  };

  return (
    <div className="flex h-full relative">
      <div className={`flex-1 p-6 transition-all duration-300 ${selectedCreativeId ? 'mr-80' : ''}`}>
        {/* 소재 카드 그리드 */}
        <div className="grid grid-cols-4 gap-4 mb-6">
          {creatives.slice(0, 4).map(creative => (
            <div
              key={creative.id}
              onClick={() => dispatch(setSelectedCreative(creative.id))}
              className={`bg-white rounded-lg shadow border-2 cursor-pointer transition-all hover:shadow-lg ${
                creative.status === 'winner' ? 'border-green-500' :
                creative.status === 'replace' ? 'border-red-500' : 'border-gray-200'
              } ${selectedCreativeId === creative.id ? 'ring-2 ring-blue-500' : ''}`}
            >
              <div className={`h-32 flex items-center justify-center ${
                creative.channel === 'naver' ? 'bg-green-50' :
                creative.channel === 'kakao' ? 'bg-yellow-50' :
                creative.channel === 'meta' ? 'bg-blue-50' : 'bg-blue-100'
              }`}>
                <span className="text-gray-400">Preview</span>
              </div>
              <div className="p-4">
                <div className="flex justify-between items-start mb-2">
                  <h4 className="font-semibold text-sm">{creative.name}</h4>
                  <Badge variant={getStatusBadgeVariant(creative.status)} size="sm">
                    {creative.status}
                  </Badge>
                </div>
                <p className="text-xs text-gray-500 mb-3">{creative.spec}</p>

                <div className="grid grid-cols-2 gap-2 text-xs">
                  <div>
                    <span className="text-gray-500">CTR</span>
                    <p className="font-semibold">{creative.ctr}%</p>
                  </div>
                  <div>
                    <span className="text-gray-500">CVR</span>
                    <p className="font-semibold">{creative.cvr}%</p>
                  </div>
                  <div>
                    <span className="text-gray-500">ROAS</span>
                    <p className="font-semibold">{creative.roas}%</p>
                  </div>
                  <div>
                    <span className="text-gray-500">CPA</span>
                    <p className="font-semibold">₩{creative.cpa.toLocaleString()}</p>
                  </div>
                </div>

                <div className="mt-3">
                  <div className="flex justify-between text-xs mb-1">
                    <span>피로도</span>
                    <span className={getFrequencyColor(creative.frequency)}>
                      {creative.frequency}
                    </span>
                  </div>
                  <ProgressBar
                    value={(creative.frequency / 5) * 100}
                    color={creative.frequency < 2 ? 'green' : creative.frequency < 3.5 ? 'amber' : 'red'}
                    height="sm"
                  />
                </div>
              </div>
            </div>
          ))}
        </div>

        {/* 소재 테이블 */}
        <div className="bg-white rounded-lg shadow border border-gray-200 mb-6">
        <div className="px-6 py-4 border-b border-gray-200">
          <h3 className="text-lg font-semibold">소재 성과 상세</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-gray-200">
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">소재명</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">매체</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">규격</th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">CTR</th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">CVR</th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">ROAS</th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">CPA</th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">Freq</th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">집행일</th>
                <th className="px-6 py-3 text-center text-xs font-medium text-gray-500 uppercase">상태</th>
                <th className="px-6 py-3 text-center text-xs font-medium text-gray-500 uppercase">액션</th>
              </tr>
            </thead>
            <tbody>
              {creatives.map(creative => (
                <tr
                  key={creative.id}
                  onClick={() => dispatch(setSelectedCreative(creative.id))}
                  className={`border-b border-gray-100 hover:bg-gray-50 cursor-pointer ${
                    creative.status === 'replace' ? 'bg-red-50' : ''
                  } ${selectedCreativeId === creative.id ? 'bg-blue-50' : ''}`}
                >
                  <td className="px-6 py-4 font-medium">{creative.name}</td>
                  <td className="px-6 py-4">{creative.channel}</td>
                  <td className="px-6 py-4">{creative.spec}</td>
                  <td className="px-6 py-4 text-right">{creative.ctr}%</td>
                  <td className="px-6 py-4 text-right">{creative.cvr}%</td>
                  <td className="px-6 py-4 text-right">{creative.roas}%</td>
                  <td className="px-6 py-4 text-right">₩{creative.cpa.toLocaleString()}</td>
                  <td className={`px-6 py-4 text-right ${getFrequencyColor(creative.frequency)}`}>
                    {creative.frequency}
                  </td>
                  <td className="px-6 py-4 text-right">{creative.days}일</td>
                  <td className="px-6 py-4 text-center">
                    <Badge variant={getStatusBadgeVariant(creative.status)}>
                      {creative.status}
                    </Badge>
                  </td>
                  <td className="px-6 py-4 text-center">
                    {creative.status === 'winner' ? (
                      <button className="text-blue-600 hover:text-blue-700 text-sm">예산 증액 →</button>
                    ) : creative.status === 'replace' ? (
                      <button className="text-red-600 hover:text-red-700 text-sm">교체 예약 →</button>
                    ) : (
                      <button className="text-gray-600 hover:text-gray-700 text-sm">새 소재 →</button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* A/B 테스트 & 소재 교체 이력 */}
      <div className="grid grid-cols-2 gap-6">
        {/* A/B 테스트 결과 */}
        {abTestResults && (
          <div className="bg-white rounded-lg shadow border border-gray-200 p-6">
            <h3 className="text-lg font-semibold mb-4">A/B 테스트 결과</h3>
            <div className="grid grid-cols-2 gap-4">
              <div className={`p-4 rounded-lg ${abTestResults.winner === 'A' ? 'bg-green-50 border-2 border-green-500' : 'bg-gray-50'}`}>
                <h4 className="font-semibold text-sm mb-3">{abTestResults.variantA.name}</h4>
                <div className="space-y-2">
                  <div className="flex justify-between text-sm">
                    <span>CTR</span>
                    <span className="font-semibold">{abTestResults.variantA.ctr}%</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span>CVR</span>
                    <span className="font-semibold">{abTestResults.variantA.cvr}%</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span>ROAS</span>
                    <span className="font-semibold">{abTestResults.variantA.roas}%</span>
                  </div>
                </div>
              </div>
              <div className={`p-4 rounded-lg ${abTestResults.winner === 'B' ? 'bg-green-50 border-2 border-green-500' : 'bg-gray-50'}`}>
                <h4 className="font-semibold text-sm mb-3">{abTestResults.variantB.name}</h4>
                <div className="space-y-2">
                  <div className="flex justify-between text-sm">
                    <span>CTR</span>
                    <span className="font-semibold">{abTestResults.variantB.ctr}%</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span>CVR</span>
                    <span className="font-semibold">{abTestResults.variantB.cvr}%</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span>ROAS</span>
                    <span className="font-semibold">{abTestResults.variantB.roas}%</span>
                  </div>
                </div>
              </div>
            </div>
            <div className="mt-4 p-3 bg-green-50 border border-green-200 rounded">
              <p className="text-sm text-green-800">
                <strong>AI 판정:</strong> A안 CTR +23% 우위 · 신뢰도 {abTestResults.confidence}%
              </p>
            </div>
            <div className="flex gap-2 mt-4">
              <button className="flex-1 bg-blue-600 text-white py-2 rounded-lg text-sm font-medium hover:bg-blue-700">
                A안 단독 전환 (HITL)
              </button>
              <button className="flex-1 bg-gray-200 text-gray-700 py-2 rounded-lg text-sm font-medium hover:bg-gray-300">
                계속 테스트
              </button>
            </div>
          </div>
        )}

        {/* 소재 교체 이력 */}
        <div className="bg-white rounded-lg shadow border border-gray-200 p-6">
          <h3 className="text-lg font-semibold mb-4">소재 교체 이력</h3>
          <div className="space-y-3">
            <div className="flex gap-3">
              <div className="w-2 h-2 bg-green-500 rounded-full mt-1.5 flex-shrink-0" />
              <div className="flex-1">
                <p className="text-sm font-medium">네이버 배너 교체 완료</p>
                <p className="text-xs text-gray-500 mt-1">3/15 · CTR 2.1% → 4.8% (+128%)</p>
              </div>
            </div>
            <div className="flex gap-3">
              <div className="w-2 h-2 bg-blue-500 rounded-full mt-1.5 flex-shrink-0" />
              <div className="flex-1">
                <p className="text-sm font-medium">메타 동영상 소재 추가</p>
                <p className="text-xs text-gray-500 mt-1">3/13 · 신규 타겟 그룹 대상</p>
              </div>
            </div>
            <div className="flex gap-3">
              <div className="w-2 h-2 bg-amber-500 rounded-full mt-1.5 flex-shrink-0" />
              <div className="flex-1">
                <p className="text-sm font-medium">카카오 와이드 배너 A/B 테스트 시작</p>
                <p className="text-xs text-gray-500 mt-1">3/10 · 2개 버전 동시 집행</p>
              </div>
            </div>
          </div>
          <div className="mt-4 p-3 bg-red-50 border border-red-200 rounded">
            <p className="text-sm text-red-800 flex items-center gap-2">
              <AlertTriangle className="w-4 h-4" />
              <strong>AI 권고:</strong> #M-04 소재 즉시 교체 필요 (Freq 4.7)
            </p>
            <button className="mt-2 text-blue-600 hover:text-blue-700 text-sm font-medium">
              새 소재 AI 생성 요청 →
            </button>
          </div>
        </div>
      </div>
    </div>

    {/* 우측 슬라이드 패널 */}
    <div
        className={`fixed right-0 top-0 h-full transform transition-transform duration-300 z-50 ${
          selectedCreativeId ? 'translate-x-0' : 'translate-x-full'
        }`}
      >
        <CreativeOptimizePanel
          creative={selectedCreative}
          onClose={() => dispatch(setSelectedCreative(null))}
        />
      </div>
    </div>
  );
};