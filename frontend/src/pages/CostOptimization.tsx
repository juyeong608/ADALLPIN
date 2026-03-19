import React from 'react';
import { BudgetSimulationTab } from '../components/cost/BudgetSimulationTab';
import { TrendingDown, DollarSign, Users } from 'lucide-react';

export const CostOptimization: React.FC = () => {
  return (
    <div className="p-6 space-y-6">
      {/* 1행: 무전환 지출 분석 & 동종업종 벤치마킹 */}
      <div className="grid grid-cols-2 gap-6">
        {/* 섹션 1: 무전환 지출 분석 */}
        <div className="bg-white rounded-lg shadow border border-gray-200">
          <div className="p-6 border-b border-gray-200">
            <h3 className="text-lg font-semibold flex items-center gap-2">
              <TrendingDown className="w-5 h-5 text-red-500" />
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
                  <tr className="hover:bg-red-50">
                    <td className="px-3 py-2 text-sm">화장품 세일</td>
                    <td className="px-3 py-2 text-sm">
                      <span className="inline-flex items-center gap-1">
                        <span className="w-2 h-2 bg-green-500 rounded-full"></span>
                        네이버
                      </span>
                    </td>
                    <td className="px-3 py-2 text-right text-red-600 font-semibold text-sm">₩456K</td>
                    <td className="px-3 py-2 text-center">
                      <button className="text-red-600 hover:text-red-700 text-xs font-medium">중지</button>
                    </td>
                  </tr>
                  <tr className="hover:bg-red-50">
                    <td className="px-3 py-2 text-sm">스킨케어 할인</td>
                    <td className="px-3 py-2 text-sm">
                      <span className="inline-flex items-center gap-1">
                        <span className="w-2 h-2 bg-blue-500 rounded-full"></span>
                        구글
                      </span>
                    </td>
                    <td className="px-3 py-2 text-right text-red-600 font-semibold text-sm">₩312K</td>
                    <td className="px-3 py-2 text-center">
                      <button className="text-red-600 hover:text-red-700 text-xs font-medium">중지</button>
                    </td>
                  </tr>
                  <tr className="hover:bg-red-50">
                    <td className="px-3 py-2 text-sm">무료배송</td>
                    <td className="px-3 py-2 text-sm">
                      <span className="inline-flex items-center gap-1">
                        <span className="w-2 h-2 bg-yellow-400 rounded-full"></span>
                        카카오
                      </span>
                    </td>
                    <td className="px-3 py-2 text-right text-red-600 font-semibold text-sm">₩234K</td>
                    <td className="px-3 py-2 text-center">
                      <button className="text-red-600 hover:text-red-700 text-xs font-medium">중지</button>
                    </td>
                  </tr>
                  <tr className="hover:bg-red-50">
                    <td className="px-3 py-2 text-sm">뷰티 이벤트</td>
                    <td className="px-3 py-2 text-sm">
                      <span className="inline-flex items-center gap-1">
                        <span className="w-2 h-2 bg-blue-600 rounded-full"></span>
                        메타
                      </span>
                    </td>
                    <td className="px-3 py-2 text-right text-red-600 font-semibold text-sm">₩189K</td>
                    <td className="px-3 py-2 text-center">
                      <button className="text-red-600 hover:text-red-700 text-xs font-medium">중지</button>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>

            {/* 요약 카드 */}
            <div className="mt-4 grid grid-cols-2 gap-3">
              <div className="p-3 bg-red-50 rounded-lg">
                <p className="text-xs text-gray-600">총 무전환 지출</p>
                <p className="text-lg font-bold text-red-600">₩1.19M</p>
                <p className="text-xs text-red-500 mt-1">월 예산의 15%</p>
              </div>
              <div className="p-3 bg-amber-50 rounded-lg">
                <p className="text-xs text-gray-600">절감 가능액</p>
                <p className="text-lg font-bold text-amber-600">₩892K</p>
                <p className="text-xs text-amber-500 mt-1">즉시 중지 권고</p>
              </div>
            </div>

            <div className="mt-4 p-3 bg-amber-50 border border-amber-200 rounded-lg">
              <p className="text-xs text-amber-800">
                <strong>AI 권고:</strong> 4개 키워드 즉시 중지 시 ROAS 12% 개선 예상
              </p>
            </div>
          </div>
        </div>

        {/* 섹션 3: 동종업종 벤치마킹 */}
        <div className="bg-white rounded-lg shadow border border-gray-200">
          <div className="p-6 border-b border-gray-200">
            <h3 className="text-lg font-semibold flex items-center gap-2">
              <Users className="w-5 h-5 text-blue-500" />
              동종업종 벤치마킹
            </h3>
          </div>
          <div className="p-6 space-y-4">
            {/* 업종 평균 비교 카드 */}
            <div className="grid grid-cols-3 gap-3">
              <div className="p-3 bg-gray-50 rounded-lg">
                <h4 className="text-xs text-gray-600 mb-1">업종 평균</h4>
                <p className="text-xl font-bold">342%</p>
                <p className="text-xs text-gray-500">ROAS</p>
              </div>
              <div className="p-3 bg-green-50 rounded-lg">
                <h4 className="text-xs text-gray-600 mb-1">우리</h4>
                <p className="text-xl font-bold text-green-600">385%</p>
                <p className="text-xs text-green-600">+43%p</p>
              </div>
              <div className="p-3 bg-blue-50 rounded-lg">
                <h4 className="text-xs text-gray-600 mb-1">상위 10%</h4>
                <p className="text-xl font-bold text-blue-600">421%</p>
                <p className="text-xs text-gray-500">목표</p>
              </div>
            </div>

            {/* 채널별 업종 평균 대비 차트 */}
            <div className="border border-gray-200 rounded-lg p-4">
              <h4 className="font-medium text-sm mb-3">채널별 업종 평균 대비</h4>
              <div className="space-y-2.5">
                <div className="flex items-center gap-3">
                  <span className="w-14 text-xs">네이버</span>
                  <div className="flex-1 bg-gray-200 rounded-full h-1.5 relative overflow-hidden">
                    <div
                      className="absolute top-0 left-0 h-1.5 bg-green-500 rounded-full"
                      style={{ width: '100%', transform: 'scaleX(1.15)', transformOrigin: 'left' }}
                    />
                  </div>
                  <span className="text-xs font-medium text-green-600 w-10 text-right">+15%</span>
                </div>
                <div className="flex items-center gap-3">
                  <span className="w-14 text-xs">카카오</span>
                  <div className="flex-1 bg-gray-200 rounded-full h-1.5 relative overflow-hidden">
                    <div className="absolute top-0 left-0 h-1.5 bg-red-500 rounded-full" style={{ width: '87%' }} />
                  </div>
                  <span className="text-xs font-medium text-red-600 w-10 text-right">-13%</span>
                </div>
                <div className="flex items-center gap-3">
                  <span className="w-14 text-xs">메타</span>
                  <div className="flex-1 bg-gray-200 rounded-full h-1.5 relative overflow-hidden">
                    <div className="absolute top-0 left-0 h-1.5 bg-red-500 rounded-full" style={{ width: '72%' }} />
                  </div>
                  <span className="text-xs font-medium text-red-600 w-10 text-right">-28%</span>
                </div>
                <div className="flex items-center gap-3">
                  <span className="w-14 text-xs">구글</span>
                  <div className="flex-1 bg-gray-200 rounded-full h-1.5 relative overflow-hidden">
                    <div
                      className="absolute top-0 left-0 h-1.5 bg-green-500 rounded-full"
                      style={{ width: '100%', transform: 'scaleX(1.32)', transformOrigin: 'left' }}
                    />
                  </div>
                  <span className="text-xs font-medium text-green-600 w-10 text-right">+32%</span>
                </div>
              </div>
            </div>

            {/* 추가 지표 */}
            <div className="grid grid-cols-2 gap-3">
              <div className="border border-gray-200 rounded-lg p-3">
                <h5 className="font-medium text-xs mb-2">CPA 비교</h5>
                <div className="space-y-1">
                  <div className="flex justify-between text-xs">
                    <span className="text-gray-600">업종</span>
                    <span>₩12.5K</span>
                  </div>
                  <div className="flex justify-between text-xs">
                    <span className="text-gray-600">우리</span>
                    <span className="text-green-600 font-medium">₩8.6K</span>
                  </div>
                  <div className="flex justify-between text-xs pt-1 border-t">
                    <span className="text-gray-600">절감</span>
                    <span className="text-green-600 font-medium">-31%</span>
                  </div>
                </div>
              </div>
              <div className="border border-gray-200 rounded-lg p-3">
                <h5 className="font-medium text-xs mb-2">CVR 비교</h5>
                <div className="space-y-1">
                  <div className="flex justify-between text-xs">
                    <span className="text-gray-600">업종</span>
                    <span>2.1%</span>
                  </div>
                  <div className="flex justify-between text-xs">
                    <span className="text-gray-600">우리</span>
                    <span className="text-green-600 font-medium">2.8%</span>
                  </div>
                  <div className="flex justify-between text-xs pt-1 border-t">
                    <span className="text-gray-600">우위</span>
                    <span className="text-green-600 font-medium">+33%</span>
                  </div>
                </div>
              </div>
            </div>

            {/* 인사이트 */}
            <div className="p-3 bg-blue-50 border border-blue-200 rounded-lg">
              <p className="text-xs text-blue-800">
                <strong>인사이트:</strong> 메타 채널만 업종 평균 이하. 타겟팅 재검토 필요
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* 2행: 예산 재배치 시뮬레이션 - 전체 너비 */}
      <div className="bg-white rounded-lg shadow border border-gray-200">
        <div className="p-6 border-b border-gray-200">
          <h3 className="text-lg font-semibold flex items-center gap-2">
            <DollarSign className="w-5 h-5 text-green-500" />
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