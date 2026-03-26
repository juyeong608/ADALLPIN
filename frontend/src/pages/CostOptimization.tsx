import React from 'react';
import { useSelector } from 'react-redux';
import { RootState } from '../app/store';
import { BudgetSimulationTab } from '../components/cost/BudgetSimulationTab';
import { TrendingDown, DollarSign } from 'lucide-react';

export const CostOptimization: React.FC = () => {
  const clientData = useSelector((state: RootState) => state.client.currentClientData);
  return (
    <div className="p-6 space-y-6">
      {/* 무전환 지출 분석 & AI 예산 재배분 제안 - 2열 */}
      <div className="grid grid-cols-2 gap-6">
        {/* 무전환 지출 분석 */}
        <div className="bg-white rounded-lg shadow border border-gray-200">
          <div className="p-6 border-b border-gray-200">
            <h3 className="text-lg font-semibold flex items-center gap-2">
              <TrendingDown className="w-5 h-5 text-danger" />
              무전환 지출 분석
            </h3>
          </div>
          <div className="p-6">
            {/* 무전환 키워드 테이블 */}
            <div className="border border-gray-200 rounded-lg overflow-hidden">
              <table className="w-full">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-3 py-2 text-left text-xs font-medium text-gray-500 uppercase">키워드</th>
                    <th className="px-3 py-2 text-left text-xs font-medium text-gray-500 uppercase">매체</th>
                    <th className="px-3 py-2 text-right text-xs font-medium text-gray-500 uppercase">지출액</th>
                    <th className="px-3 py-2 text-center text-xs font-medium text-gray-500 uppercase">액션</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-200">
                  {clientData?.noConversionKeywords?.slice(0, 4).map((keyword, index) => (
                    <tr key={index} className="hover:bg-danger-bg">
                      <td className="px-3 py-2 text-sm">{keyword.keyword}</td>
                      <td className="px-3 py-2 text-sm">
                        <span className="inline-flex items-center gap-1">
                          <span className={`w-2 h-2 rounded-full ${
                            keyword.channel === 'naver' ? 'bg-naver' :
                            keyword.channel === 'kakao' ? 'bg-kakao' :
                            keyword.channel === 'meta' ? 'bg-meta' :
                            'bg-google'
                          }`}></span>
                          {keyword.channel === 'naver' ? '네이버' :
                           keyword.channel === 'kakao' ? '카카오' :
                           keyword.channel === 'meta' ? '메타' : '구글'}
                        </span>
                      </td>
                      <td className="px-3 py-2 text-right text-danger font-semibold text-sm">
                        ₩{Math.round(keyword.spend / 1000)}K
                      </td>
                      <td className="px-3 py-2 text-center">
                        <button className="text-danger hover:text-danger-dark text-xs font-medium">중지</button>
                      </td>
                    </tr>
                  )) || (
                    <>
                      <tr className="hover:bg-danger-bg">
                        <td className="px-3 py-2 text-sm">화장품 세일</td>
                        <td className="px-3 py-2 text-sm">
                          <span className="inline-flex items-center gap-1">
                            <span className="w-2 h-2 bg-naver rounded-full"></span>
                            네이버
                          </span>
                        </td>
                        <td className="px-3 py-2 text-right text-danger font-semibold text-sm">₩456K</td>
                        <td className="px-3 py-2 text-center">
                          <button className="text-danger hover:text-danger-dark text-xs font-medium">중지</button>
                        </td>
                      </tr>
                      <tr className="hover:bg-danger-bg">
                        <td className="px-3 py-2 text-sm">스킨케어 할인</td>
                        <td className="px-3 py-2 text-sm">
                          <span className="inline-flex items-center gap-1">
                            <span className="w-2 h-2 bg-google rounded-full"></span>
                            구글
                          </span>
                        </td>
                        <td className="px-3 py-2 text-right text-danger font-semibold text-sm">₩312K</td>
                        <td className="px-3 py-2 text-center">
                          <button className="text-danger hover:text-danger-dark text-xs font-medium">중지</button>
                        </td>
                      </tr>
                      <tr className="hover:bg-danger-bg">
                        <td className="px-3 py-2 text-sm">무료배송</td>
                        <td className="px-3 py-2 text-sm">
                          <span className="inline-flex items-center gap-1">
                            <span className="w-2 h-2 bg-kakao rounded-full"></span>
                            카카오
                          </span>
                        </td>
                        <td className="px-3 py-2 text-right text-danger font-semibold text-sm">₩234K</td>
                        <td className="px-3 py-2 text-center">
                          <button className="text-danger hover:text-danger-dark text-xs font-medium">중지</button>
                        </td>
                      </tr>
                      <tr className="hover:bg-danger-bg">
                        <td className="px-3 py-2 text-sm">뷰티 이벤트</td>
                        <td className="px-3 py-2 text-sm">
                          <span className="inline-flex items-center gap-1">
                            <span className="w-2 h-2 bg-meta rounded-full"></span>
                            메타
                          </span>
                        </td>
                        <td className="px-3 py-2 text-right text-danger font-semibold text-sm">₩189K</td>
                        <td className="px-3 py-2 text-center">
                          <button className="text-danger hover:text-danger-dark text-xs font-medium">중지</button>
                        </td>
                      </tr>
                    </>
                  )}
                </tbody>
              </table>
            </div>

            {/* 요약 카드 */}
            <div className="mt-4 grid grid-cols-2 gap-3">
              <div className="p-3 bg-danger-bg rounded-lg">
                <p className="text-xs text-gray-600">총 무전환 지출</p>
                <p className="text-lg font-bold text-danger">₩1.19M</p>
                <p className="text-xs text-danger-dark mt-1">월 예산의 15%</p>
              </div>
              <div className="p-3 bg-warning-bg rounded-lg">
                <p className="text-xs text-gray-600">절감 가능액</p>
                <p className="text-lg font-bold text-warning">₩892K</p>
                <p className="text-xs text-warning-dark mt-1">즉시 중지 권고</p>
              </div>
            </div>

            <div className="mt-4 p-3 bg-warning-bg border border-warning/30 rounded-lg">
              <p className="text-xs text-warning-dark">
                <strong>AI 권고:</strong> 4개 키워드 즉시 중지 시 ROAS 12% 개선 예상
              </p>
            </div>
          </div>
        </div>

        {/* AI 예산 재배분 제안 (채널분석에서 이동) */}
        <div className="bg-white rounded-lg shadow border border-gray-200">
          <div className="p-6 border-b border-gray-200">
            <h3 className="text-lg font-semibold">AI 예산 재배분 제안</h3>
          </div>
          <div className="p-6">
            <div className="grid grid-cols-2 gap-6">
              <div>
                <p className="text-sm text-gray-500 mb-3 font-semibold">현재 배분</p>
                <div className="space-y-3">
                  {clientData?.budgetReallocation?.current ? (
                    Object.entries(clientData.budgetReallocation.current).map(([channel, budget], index) => {
                      const channelLabels = {
                        naver: '네이버',
                        kakao: '카카오',
                        meta: '메타',
                        google: '구글'
                      };
                      return (
                        <div key={index} className="flex justify-between items-center">
                          <span className="text-sm">{channelLabels[channel as keyof typeof channelLabels]}</span>
                          <span className="text-sm font-medium">₩{Math.round(budget / 1000)}K</span>
                        </div>
                      );
                    })
                  ) : (
                    <>
                      <div className="flex justify-between items-center">
                        <span className="text-sm">네이버</span>
                        <span className="text-sm font-medium">₩780K</span>
                      </div>
                      <div className="flex justify-between items-center">
                        <span className="text-sm">카카오</span>
                        <span className="text-sm font-medium">₩510K</span>
                      </div>
                      <div className="flex justify-between items-center">
                        <span className="text-sm">메타</span>
                        <span className="text-sm font-medium">₩610K</span>
                      </div>
                      <div className="flex justify-between items-center">
                        <span className="text-sm">구글</span>
                        <span className="text-sm font-medium">₩240K</span>
                      </div>
                    </>
                  )}
                </div>
              </div>
              <div>
                <p className="text-sm text-gray-500 mb-3 font-semibold">AI 추천 배분</p>
                <div className="space-y-3">
                  {clientData?.budgetReallocation?.recommended ? (
                    Object.entries(clientData.budgetReallocation.recommended).map(([channel, budget], index) => {
                      const channelLabels = {
                        naver: '네이버',
                        kakao: '카카오',
                        meta: '메타',
                        google: '구글'
                      };
                      const currentBudget = clientData?.budgetReallocation?.current?.[channel as keyof typeof clientData.budgetReallocation.current] || 0;
                      const diff = budget - currentBudget;
                      return (
                        <div key={index} className="flex justify-between items-center">
                          <span className="text-sm">{channelLabels[channel as keyof typeof channelLabels]}</span>
                          <span className={`text-sm font-medium ${diff > 0 ? 'text-success' : diff < 0 ? 'text-danger' : ''}`}>
                            ₩{Math.round(budget / 1000)}K {diff !== 0 && `(${diff > 0 ? '+' : ''}${Math.round(diff / 1000)}K)`}
                          </span>
                        </div>
                      );
                    })
                  ) : (
                    <>
                      <div className="flex justify-between items-center">
                        <span className="text-sm">네이버</span>
                        <span className="text-sm font-medium">₩780K</span>
                      </div>
                      <div className="flex justify-between items-center">
                        <span className="text-sm">카카오</span>
                        <span className="text-sm font-medium">₩360K (-150K)</span>
                      </div>
                      <div className="flex justify-between items-center">
                        <span className="text-sm">메타</span>
                        <span className="text-sm font-medium text-red-600">₩460K (-150K)</span>
                      </div>
                      <div className="flex justify-between items-center">
                        <span className="text-sm">구글</span>
                        <span className="text-sm font-medium text-green-600">₩540K (+300K)</span>
                      </div>
                    </>
                  )}
                </div>
              </div>
            </div>

            <div className="mt-6 p-4 bg-green-50 border border-green-200 rounded-lg">
              <p className="text-sm text-green-800 font-medium">
                예상 효과: {clientData?.budgetReallocation?.expectedEffect
                  ? `ROAS +${clientData.budgetReallocation.expectedEffect.roasChange}%p, 전환 +${clientData.budgetReallocation.expectedEffect.conversionsChange}건`
                  : 'ROAS 385% → 412% (+27%p), 전환수 +18건, CPA -8%'}
              </p>
            </div>

            <button className="w-full mt-6 bg-accent text-white py-3 rounded-lg font-medium hover:bg-accent/90 transition-colors">
              승인 → 자동 적용
            </button>
          </div>
        </div>
      </div>

      {/* 예산 재배치 시뮬레이션 - 전체 너비 */}
      <div className="bg-white rounded-lg shadow border border-gray-200">
        <div className="p-6 border-b border-gray-200">
          <h3 className="text-lg font-semibold flex items-center gap-2">
            <DollarSign className="w-5 h-5 text-success" />
            예산 재배치 시뮬레이션
          </h3>
        </div>
        <div className="p-6">
          <BudgetSimulationTab />
        </div>
      </div>
    </div>
  );
};