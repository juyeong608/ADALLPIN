import React from 'react';
import { KpiSummaryRow } from '../components/campaign/KpiSummaryRow';
import { ChannelTable } from '../components/campaign/ChannelTable';
import { AiInsightPanel } from '../components/campaign/AiInsightPanel';
import { useSelector } from 'react-redux';
import { RootState } from '../app/store';
import { ChevronRight } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { Badge } from '../components/common/Badge';

export const CampaignHome: React.FC = () => {
  const navigate = useNavigate();
  const hitlItems = useSelector((state: RootState) => state.hitl.items);
  const channels = useSelector((state: RootState) => state.campaign.channels);

  const pendingHitlItems = hitlItems.filter(item =>
    item.status === 'pending' || item.status === 'delayed'
  ).slice(0, 3);

  return (
    <div className="p-6">
      <KpiSummaryRow />

      <div className="grid grid-cols-3 gap-6 mb-6">
        <div className="col-span-2">
          <ChannelTable />
        </div>
        <div>
          <AiInsightPanel />
        </div>
      </div>

      <div className="grid grid-cols-3 gap-6">
        {/* KPI 예측 */}
        <div className="bg-white rounded-lg shadow border border-gray-200 p-6">
          <h3 className="text-lg font-semibold mb-6">월 KPI 달성 예측</h3>
          <div className="space-y-5">
            <div>
              <div className="flex justify-between items-center mb-3">
                <span className="text-base text-gray-700 font-medium">전환 수</span>
                <span className="text-base font-bold text-gray-900">2,471 / 3,920</span>
              </div>
              <div className="relative">
                <div className="w-full bg-gray-200 rounded-full h-3">
                  <div className="bg-blue-600 h-3 rounded-full" style={{ width: '63%' }} />
                </div>
                <div className="absolute right-0 -top-5 text-sm font-bold text-blue-600">63%</div>
              </div>
            </div>
            <div>
              <div className="flex justify-between items-center mb-3">
                <span className="text-base text-gray-700 font-medium">광고비</span>
                <span className="text-base font-bold text-gray-900">₩21.4M / ₩30M</span>
              </div>
              <div className="relative">
                <div className="w-full bg-gray-200 rounded-full h-3">
                  <div className="bg-green-600 h-3 rounded-full" style={{ width: '71%' }} />
                </div>
                <div className="absolute right-0 -top-5 text-sm font-bold text-green-600">71%</div>
              </div>
            </div>
            <div>
              <div className="flex justify-between items-center mb-3">
                <span className="text-base text-gray-700 font-medium">ROAS</span>
                <span className="text-base font-bold text-gray-900">385% / 350%</span>
              </div>
              <div className="relative">
                <div className="w-full bg-gray-200 rounded-full h-3 overflow-hidden">
                  <div className="bg-green-600 h-3 rounded-full" style={{ width: '100%' }} />
                </div>
                <div className="absolute right-0 -top-5 text-sm font-bold text-green-600">110% ✓</div>
              </div>
            </div>
            <div className="pt-3 border-t border-gray-100">
              <div className="flex items-center justify-between">
                <span className="text-xs text-gray-500 font-medium">진행 상황</span>
                <div className="flex items-center gap-3">
                  {/* Circular progress indicator */}
                  <div className="relative w-12 h-12">
                    <svg className="transform -rotate-90 w-12 h-12">
                      <circle
                        cx="24"
                        cy="24"
                        r="20"
                        stroke="#E5E7EB"
                        strokeWidth="4"
                        fill="none"
                      />
                      <circle
                        cx="24"
                        cy="24"
                        r="20"
                        stroke="#4B5563"
                        strokeWidth="4"
                        fill="none"
                        strokeDasharray={`${2 * Math.PI * 20}`}
                        strokeDashoffset={`${2 * Math.PI * 20 * (1 - 0.55)}`}
                        strokeLinecap="round"
                      />
                    </svg>
                    <div className="absolute inset-0 flex items-center justify-center">
                      <span className="text-xs font-bold text-gray-700">55%</span>
                    </div>
                  </div>
                  <div className="text-right">
                    <p className="text-sm font-semibold text-gray-900">17일 경과</p>
                    <p className="text-xs text-gray-500">31일 중</p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* HITL 대기 큐 */}
        <div className="bg-white rounded-lg shadow border border-gray-200">
          <div className="px-6 py-4 border-b border-gray-200 flex justify-between items-center">
            <h3 className="text-lg font-semibold">HITL 승인 대기</h3>
            <button
              onClick={() => navigate('/hitl')}
              className="text-sm text-blue-600 hover:text-blue-700 flex items-center gap-1"
            >
              전체보기 <ChevronRight className="w-4 h-4" />
            </button>
          </div>
          <div className="p-6">
            <div className="space-y-3">
              {pendingHitlItems.map(item => (
                <div key={item.id} className="flex items-start gap-3">
                  <Badge variant={item.type === 'creative' ? 'info' : item.type === 'budget' ? 'warning' : 'gray'}>
                    {item.type === 'creative' ? '소재' :
                     item.type === 'budget' ? '예산' :
                     item.type === 'report' ? '보고서' : '캠페인'}
                  </Badge>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium truncate">{item.title}</p>
                    <p className="text-xs text-gray-500 mt-1">
                      {item.createdAt} · 대기 {item.waitMinutes}분
                      {item.waitMinutes > 180 && (
                        <span className="text-red-600 ml-2">⚠ 3시간 이상</span>
                      )}
                    </p>
                  </div>
                  <button
                    onClick={() => navigate('/hitl')}
                    className="text-blue-600 hover:text-blue-700"
                  >
                    <ChevronRight className="w-4 h-4" />
                  </button>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* 매체별 예산 소진 */}
        <div className="bg-white rounded-lg shadow border border-gray-200 p-6">
          <h3 className="text-lg font-semibold mb-4">매체별 예산 소진</h3>
          <div className="space-y-4">
            {channels.map(channel => {
              const channelName = {
                naver: '네이버',
                kakao: '카카오',
                meta: '메타',
                google: '구글'
              }[channel.channel];

              const isWarning = channel.budgetRate >= 85;
              const isDanger = channel.budgetRate >= 95;

              return (
                <div key={channel.channel}>
                  <div className="flex items-center justify-between mb-1">
                    <div className="flex items-center gap-2">
                      <div className={`w-2 h-2 rounded-full ${
                        channel.channel === 'naver' ? 'bg-[#03CF5D]' :
                        channel.channel === 'kakao' ? 'bg-[#FFCD00]' :
                        channel.channel === 'meta' ? 'bg-[#1877F2]' : 'bg-[#4285F4]'
                      }`} />
                      <span className="text-sm font-medium">{channelName}</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className={`text-sm font-semibold ${
                        isDanger ? 'text-red-600' :
                        isWarning ? 'text-amber-600' : 'text-gray-700'
                      }`}>
                        {channel.budgetRate}%
                      </span>
                      {isWarning && (
                        <span className={`text-xs px-1.5 py-0.5 rounded ${
                          isDanger ? 'bg-red-100 text-red-700' : 'bg-amber-100 text-amber-700'
                        }`}>
                          {isDanger ? '초과임박' : '주의'}
                        </span>
                      )}
                    </div>
                  </div>
                  <div className="relative">
                    <div className="w-full bg-gray-200 rounded-full h-2">
                      <div
                        className={`h-2 rounded-full transition-all duration-500 ${
                          isDanger ? 'bg-red-500' :
                          isWarning ? 'bg-amber-500' :
                          channel.channel === 'naver' ? 'bg-[#03CF5D]' :
                          channel.channel === 'kakao' ? 'bg-[#FFCD00]' :
                          channel.channel === 'meta' ? 'bg-[#1877F2]' : 'bg-[#4285F4]'
                        }`}
                        style={{ width: `${Math.min(channel.budgetRate, 100)}%` }}
                      />
                    </div>
                  </div>
                </div>
              );
            })}
            <div className="border-t pt-4 mt-2">
              <div className="flex justify-between items-center mb-2">
                <span className="text-sm font-semibold text-gray-900">통합 예산</span>
                <div className="flex items-center gap-2">
                  <span className="text-sm font-bold text-gray-900">71%</span>
                  <span className="text-xs text-green-600 bg-green-50 px-2 py-0.5 rounded">정상</span>
                </div>
              </div>
              <div className="relative">
                <div className="w-full bg-gray-200 rounded-full h-3">
                  <div className="bg-gradient-to-r from-gray-600 to-gray-800 h-3 rounded-full" style={{ width: '71%' }} />
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};