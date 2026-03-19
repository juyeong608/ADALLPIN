import React, { useState } from 'react';
import { useSelector, useDispatch } from 'react-redux';
import { RootState } from '../app/store';
import { BudgetSimulationTab } from '../components/cost/BudgetSimulationTab';
import { TrendingDown, DollarSign, Users } from 'lucide-react';

export const CostOptimization: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'waste' | 'simulation' | 'benchmark'>('waste');

  return (
    <div className="p-6">
      {/* 탭 네비게이션 */}
      <div className="bg-white rounded-t-lg shadow border border-gray-200">
        <div className="flex border-b border-gray-200">
          <button
            onClick={() => setActiveTab('waste')}
            className={`flex-1 px-6 py-3 text-sm font-medium transition-colors ${
              activeTab === 'waste'
                ? 'text-indigo-600 border-b-2 border-indigo-600 bg-indigo-50'
                : 'text-gray-600 hover:text-gray-800 hover:bg-gray-50'
            }`}
          >
            <div className="flex items-center justify-center gap-2">
              <TrendingDown className="w-4 h-4" />
              무전환 지출 분석
            </div>
          </button>
          <button
            onClick={() => setActiveTab('simulation')}
            className={`flex-1 px-6 py-3 text-sm font-medium transition-colors ${
              activeTab === 'simulation'
                ? 'text-indigo-600 border-b-2 border-indigo-600 bg-indigo-50'
                : 'text-gray-600 hover:text-gray-800 hover:bg-gray-50'
            }`}
          >
            <div className="flex items-center justify-center gap-2">
              <DollarSign className="w-4 h-4" />
              예산 재배치 시뮬레이션
            </div>
          </button>
          <button
            onClick={() => setActiveTab('benchmark')}
            className={`flex-1 px-6 py-3 text-sm font-medium transition-colors ${
              activeTab === 'benchmark'
                ? 'text-indigo-600 border-b-2 border-indigo-600 bg-indigo-50'
                : 'text-gray-600 hover:text-gray-800 hover:bg-gray-50'
            }`}
          >
            <div className="flex items-center justify-center gap-2">
              <Users className="w-4 h-4" />
              동종업종 벤치마킹
            </div>
          </button>
        </div>
      </div>

      {/* 탭 컨텐츠 */}
      <div className="bg-white rounded-b-lg shadow border-x border-b border-gray-200 p-6">
        {activeTab === 'waste' && (
          <div className="space-y-6">
            <h3 className="text-lg font-semibold">무전환 지출 분석</h3>

            {/* 무전환 키워드 테이블 */}
            <div className="border border-gray-200 rounded-lg overflow-hidden">
              <table className="w-full">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">키워드</th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">매체</th>
                    <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase">클릭수</th>
                    <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase">지출액</th>
                    <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase">전환수</th>
                    <th className="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase">액션</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-200">
                  <tr className="hover:bg-red-50">
                    <td className="px-4 py-3">화장품 세일</td>
                    <td className="px-4 py-3">네이버</td>
                    <td className="px-4 py-3 text-right">1,234</td>
                    <td className="px-4 py-3 text-right text-red-600 font-semibold">₩456,000</td>
                    <td className="px-4 py-3 text-right text-red-600 font-semibold">0</td>
                    <td className="px-4 py-3 text-center">
                      <button className="text-red-600 hover:text-red-700 text-sm font-medium">중지 →</button>
                    </td>
                  </tr>
                  <tr className="hover:bg-red-50">
                    <td className="px-4 py-3">스킨케어 할인</td>
                    <td className="px-4 py-3">구글</td>
                    <td className="px-4 py-3 text-right">892</td>
                    <td className="px-4 py-3 text-right text-red-600 font-semibold">₩312,000</td>
                    <td className="px-4 py-3 text-right text-red-600 font-semibold">0</td>
                    <td className="px-4 py-3 text-center">
                      <button className="text-red-600 hover:text-red-700 text-sm font-medium">중지 →</button>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>

            <div className="p-4 bg-amber-50 border border-amber-200 rounded-lg">
              <p className="text-sm text-amber-800">
                <strong>AI 분석:</strong> 총 ₩768,000이 무전환 키워드에 소진되고 있습니다. 즉시 중지 시 월 예산의 12% 절감 가능.
              </p>
            </div>
          </div>
        )}

        {activeTab === 'simulation' && <BudgetSimulationTab />}

        {activeTab === 'benchmark' && (
          <div className="space-y-6">
            <h3 className="text-lg font-semibold">동종업종 벤치마킹</h3>

            <div className="grid grid-cols-3 gap-4">
              <div className="p-4 bg-gray-50 rounded-lg">
                <h4 className="font-medium text-sm mb-2">업종 평균 ROAS</h4>
                <p className="text-2xl font-bold">342%</p>
                <p className="text-xs text-gray-500 mt-1">화장품/뷰티 카테고리</p>
              </div>
              <div className="p-4 bg-gray-50 rounded-lg">
                <h4 className="font-medium text-sm mb-2">우리 ROAS</h4>
                <p className="text-2xl font-bold text-green-600">385%</p>
                <p className="text-xs text-green-600 mt-1">평균 대비 +43%p</p>
              </div>
              <div className="p-4 bg-gray-50 rounded-lg">
                <h4 className="font-medium text-sm mb-2">상위 10% ROAS</h4>
                <p className="text-2xl font-bold text-blue-600">421%</p>
                <p className="text-xs text-gray-500 mt-1">목표 수준</p>
              </div>
            </div>

            <div className="border border-gray-200 rounded-lg p-4">
              <h4 className="font-medium mb-3">채널별 업종 평균 대비</h4>
              <div className="space-y-3">
                <div className="flex items-center gap-4">
                  <span className="w-20 text-sm">네이버</span>
                  <div className="flex-1 bg-gray-200 rounded-full h-2 relative">
                    <div className="absolute top-0 left-0 h-2 bg-green-500 rounded-full" style={{ width: '115%' }} />
                  </div>
                  <span className="text-sm font-medium text-green-600">+15%</span>
                </div>
                <div className="flex items-center gap-4">
                  <span className="w-20 text-sm">카카오</span>
                  <div className="flex-1 bg-gray-200 rounded-full h-2 relative">
                    <div className="absolute top-0 left-0 h-2 bg-red-500 rounded-full" style={{ width: '87%' }} />
                  </div>
                  <span className="text-sm font-medium text-red-600">-13%</span>
                </div>
                <div className="flex items-center gap-4">
                  <span className="w-20 text-sm">메타</span>
                  <div className="flex-1 bg-gray-200 rounded-full h-2 relative">
                    <div className="absolute top-0 left-0 h-2 bg-red-500 rounded-full" style={{ width: '72%' }} />
                  </div>
                  <span className="text-sm font-medium text-red-600">-28%</span>
                </div>
                <div className="flex items-center gap-4">
                  <span className="w-20 text-sm">구글</span>
                  <div className="flex-1 bg-gray-200 rounded-full h-2 relative">
                    <div className="absolute top-0 left-0 h-2 bg-green-500 rounded-full" style={{ width: '132%' }} />
                  </div>
                  <span className="text-sm font-medium text-green-600">+32%</span>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};