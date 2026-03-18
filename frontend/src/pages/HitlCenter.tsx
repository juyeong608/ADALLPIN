import React, { useState } from 'react';
import { useSelector, useDispatch } from 'react-redux';
import { RootState } from '../app/store';
import { selectItem, setActiveTab, approveItem, rejectItem, snoozeItem } from '../features/hitl/hitlSlice';
import { Badge } from '../components/common/Badge';
import { Clock, CheckCircle, XCircle, AlertCircle } from 'lucide-react';
import type { HitlItem } from '../types';

// TimerStrip 인라인 컴포넌트
const TimerStrip = ({
  waitMinutes,
  consequence,
  urgency,
}: {
  waitMinutes: number;
  consequence?: string;
  urgency: string;
}) => {
  const formatWait = (min: number) => {
    if (min < 60) return `${min}분 대기`;
    const h = Math.floor(min / 60);
    const m = min % 60;
    return m > 0 ? `${h}시간 ${m}분 대기` : `${h}시간 대기`;
  };
  const style =
    urgency === 'critical'
      ? 'bg-red-50 border border-red-200 text-red-700'
      : urgency === 'warning'
      ? 'bg-amber-50 border border-amber-200 text-amber-700'
      : 'bg-gray-50 border border-gray-200 text-gray-500';
  return (
    <div className={`flex items-center justify-between px-3 py-2 rounded-lg text-xs mb-4 ${style}`}>
      <span>⏱ {formatWait(waitMinutes)}</span>
      {consequence && <span>{consequence}</span>}
    </div>
  );
};

// ReportEditor 인라인 컴포넌트
const ReportEditor = ({ itemId }: { itemId: string }) => {
  const dispatch = useDispatch();
  const [content, setContent] = useState(
    '이번 주 캠페인은 통합 ROAS 385%를 기록하며 목표 350% 대비 10%p 초과 달성했습니다. 구글 채널이 510%로 가장 높은 효율을 보였으며, 메타 소재 피로도로 인한 CTR 하락이 개선 과제로 확인됩니다.',
  );
  return (
    <div>
      <textarea
        value={content}
        onChange={(e) => setContent(e.target.value)}
        rows={5}
        className="w-full text-sm p-3 border border-blue-400 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-400 resize-none"
      />
      <div className="flex gap-2 mt-3">
        <button
          onClick={() => dispatch(approveItem(itemId))}
          className="flex-1 bg-blue-600 text-white py-2 rounded-lg text-sm font-medium hover:bg-blue-700"
        >
          확인 후 발송
        </button>
        <button className="px-4 py-2 border border-gray-200 rounded-lg text-sm text-gray-600 hover:bg-gray-50">
          추가 수정
        </button>
      </div>
    </div>
  );
};

// BudgetChoiceSelector 인라인 컴포넌트
const BudgetChoiceSelector = ({ item }: { item: HitlItem }) => {
  const dispatch = useDispatch();
  const [selected, setSelected] = useState<string | null>(null);
  return (
    <div>
      <p className="text-sm font-semibold mb-3">어떤 방향으로 할까요?</p>
      <div className="grid grid-cols-2 gap-3 mb-4">
        {item.choices?.map((choice) => (
          <div
            key={choice.id}
            onClick={() => setSelected(choice.id)}
            className={`p-4 rounded-xl border-2 cursor-pointer transition-all ${
              selected === choice.id
                ? 'border-green-500 bg-green-50'
                : choice.isRecommended
                ? 'border-green-200 bg-green-50/30 hover:border-green-400'
                : 'border-gray-200 hover:border-gray-300'
            }`}
          >
            {choice.isRecommended && (
              <span className="text-xs font-semibold text-green-600 bg-green-100 px-2 py-0.5 rounded-full mb-2 inline-block">
                AI 추천
              </span>
            )}
            <p className="font-semibold text-sm mb-1">{choice.label}</p>
            <p className="text-xs text-gray-500 mb-2">{choice.description}</p>
            <p className={`text-xs font-medium ${
              choice.effectType === 'positive' ? 'text-green-600' :
              choice.effectType === 'warning' ? 'text-amber-600' : 'text-gray-500'
            }`}>
              {choice.effect}
            </p>
          </div>
        ))}
      </div>
      {item.consequence && (
        <div className="bg-amber-50 border border-amber-200 rounded-lg px-3 py-2 text-xs text-amber-700 mb-4">
          ⚠ 선택하지 않으면: {item.consequence}
        </div>
      )}
      <div className="flex gap-2">
        <button
          onClick={() => selected && dispatch(approveItem(item.id))}
          disabled={!selected}
          className="flex-1 bg-blue-600 text-white py-2.5 rounded-lg text-sm font-semibold hover:bg-blue-700 disabled:opacity-40 disabled:cursor-not-allowed"
        >
          {selected ? '선택 확정' : '선택지를 골라주세요'}
        </button>
        <button
          onClick={() => dispatch(snoozeItem(item.id))}
          className="px-4 py-2.5 border border-gray-200 rounded-lg text-sm text-gray-500 hover:bg-gray-50"
        >
          나중에
        </button>
      </div>
    </div>
  );
};

export const HitlCenter: React.FC = () => {
  const dispatch = useDispatch();
  const { items, selectedId, activeTab } = useSelector((state: RootState) => state.hitl);

  const selectedItem = items.find(item => item.id === selectedId);

  const filteredItems = activeTab === 'all' ? items :
    activeTab === 'history' ? items.filter(item => item.status === 'approved' || item.status === 'rejected') :
    items.filter(item => item.type === activeTab && (item.status === 'pending' || item.status === 'delayed'));

  const tabs = [
    { key: 'all', label: '전체', count: items.length },
    { key: 'creative', label: '소재 초안', count: items.filter(i => i.type === 'creative').length },
    { key: 'budget', label: '예산 재배분', count: items.filter(i => i.type === 'budget').length },
    { key: 'report', label: '보고서 발송', count: items.filter(i => i.type === 'report').length },
    { key: 'campaign', label: '캠페인 세팅', count: items.filter(i => i.type === 'campaign').length },
    { key: 'history', label: '완료 이력', count: items.filter(i => i.status === 'approved' || i.status === 'rejected').length },
  ];

  const getTypeIcon = (type: string) => {
    const iconClass = "w-8 h-8";
    const colors = {
      creative: 'bg-blue-100 text-blue-600',
      budget: 'bg-amber-100 text-amber-600',
      report: 'bg-gray-100 text-gray-600',
      campaign: 'bg-purple-100 text-purple-600',
    };

    return (
      <div className={`w-12 h-12 rounded-lg flex items-center justify-center ${colors[type as keyof typeof colors]}`}>
        <span className="text-lg font-bold">
          {type === 'creative' ? '소' :
           type === 'budget' ? '예' :
           type === 'report' ? '보' : '캠'}
        </span>
      </div>
    );
  };

  const getWaitTimeColor = (minutes: number) => {
    if (minutes >= 180) return 'text-red-600 bg-red-50';
    if (minutes >= 60) return 'text-amber-600 bg-amber-50';
    return 'text-gray-600 bg-gray-50';
  };

  return (
    <div className="h-full flex flex-col">
      {/* 헤더 */}
      <div className="px-6 py-4 bg-white border-b border-gray-200">
        <div className="flex justify-between items-center">
          <div className="flex items-center gap-4">
            <h2 className="text-xl font-bold">HITL 승인 센터</h2>
            <Badge variant="danger" size="md">
              긴급 {items.filter(i => i.waitMinutes >= 180).length}건
            </Badge>
          </div>
          <div className="text-sm text-gray-500">
            총 {items.filter(i => i.status === 'pending' || i.status === 'delayed').length}건 대기 중
          </div>
        </div>
      </div>

      {/* 탭 */}
      <div className="bg-white border-b border-gray-200">
        <div className="flex gap-1 px-6">
          {tabs.map(tab => (
            <button
              key={tab.key}
              onClick={() => dispatch(setActiveTab(tab.key as any))}
              className={`px-4 py-3 text-sm font-medium transition-colors ${
                activeTab === tab.key
                  ? 'text-blue-600 border-b-2 border-blue-600'
                  : 'text-gray-600 hover:text-gray-900'
              }`}
            >
              {tab.label} ({tab.count})
            </button>
          ))}
        </div>
      </div>

      {/* 메인 콘텐츠 */}
      <div className="flex-1 flex overflow-hidden">
        {/* 좌측 큐 리스트 */}
        <div className="w-1/3 bg-gray-50 border-r border-gray-200 overflow-y-auto">
          <div className="p-4 space-y-3">
            {filteredItems.map(item => (
              <div
                key={item.id}
                onClick={() => dispatch(selectItem(item.id))}
                className={`bg-white rounded-lg p-4 cursor-pointer transition-all ${
                  selectedId === item.id ? 'ring-2 ring-blue-500 shadow-md' : 'hover:shadow'
                }`}
              >
                <div className="flex gap-3">
                  {getTypeIcon(item.type)}
                  <div className="flex-1 min-w-0">
                    <h4 className="font-medium text-sm truncate">{item.title}</h4>
                    <p className="text-xs text-gray-500 mt-1 truncate">{item.description}</p>
                    <div className="flex items-center gap-3 mt-2">
                      <span className="text-xs text-gray-500">{item.clientName}</span>
                      <span className="text-xs text-gray-400">·</span>
                      <span className="text-xs text-gray-500">{item.createdAt}</span>
                      <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${getWaitTimeColor(item.waitMinutes)}`}>
                        <Clock className="w-3 h-3 inline mr-1" />
                        {item.waitMinutes}분
                      </span>
                    </div>
                    {item.status !== 'pending' && item.status !== 'delayed' && (
                      <div className="mt-2">
                        <Badge
                          variant={item.status === 'approved' ? 'success' : 'danger'}
                          size="sm"
                        >
                          {item.status === 'approved' ? '승인됨' : '반려됨'}
                        </Badge>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* 우측 상세 패널 */}
        <div className="flex-1 bg-white overflow-y-auto">
          {selectedItem ? (
            <div className="p-6">
              <div className="mb-6">
                <div className="flex items-center gap-2 mb-2">
                  <Badge
                    variant={
                      selectedItem.type === 'creative' ? 'info' :
                      selectedItem.type === 'budget' ? 'warning' : 'gray'
                    }
                    size="md"
                  >
                    {selectedItem.type === 'creative' ? '소재 초안' :
                     selectedItem.type === 'budget' ? '예산 재배분' :
                     selectedItem.type === 'report' ? '보고서' : '캠페인'}
                  </Badge>
                  {selectedItem.waitMinutes >= 180 && (
                    <Badge variant="danger" size="md">
                      <AlertCircle className="w-3 h-3 inline mr-1" />
                      3시간 이상 대기
                    </Badge>
                  )}
                </div>
                <h2 className="text-2xl font-bold mb-2">{selectedItem.title}</h2>
                <p className="text-gray-600">{selectedItem.description}</p>
                <div className="flex gap-4 mt-4 text-sm text-gray-500">
                  <span>클라이언트: <strong>{selectedItem.clientName}</strong></span>
                  <span>생성 시각: <strong>{selectedItem.createdAt}</strong></span>
                  <span>대기 시간: <strong className={selectedItem.waitMinutes >= 180 ? 'text-red-600' : ''}>
                    {selectedItem.waitMinutes}분
                  </strong></span>
                </div>
              </div>

              {/* 컨텐츠 영역 (타입별 상세) */}
              <div className="border-t pt-6">
                {selectedItem.type === 'creative' && (
                  <div>
                    <h3 className="font-semibold mb-4">소재 초안 미리보기</h3>
                    <TimerStrip
                      waitMinutes={selectedItem.waitMinutes}
                      consequence={selectedItem.consequence}
                      urgency={selectedItem.urgency}
                    />
                    <div className="grid grid-cols-3 gap-4 mb-6">
                      {[1, 2, 3].map(i => (
                        <div key={i} className="border rounded-lg p-4">
                          <div className="bg-gray-100 h-32 rounded mb-3 flex items-center justify-center">
                            <span className="text-gray-400">소재 #{i}</span>
                          </div>
                          <p className="text-sm font-medium">배너 250×250</p>
                          <p className="text-xs text-gray-500 mt-1">CTR 예측: 4.2%</p>
                        </div>
                      ))}
                    </div>
                    <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
                      <h4 className="font-semibold text-sm mb-2">AI 생성 근거</h4>
                      <div className="space-y-2 text-sm">
                        <div className="flex">
                          <span className="text-gray-600 w-20">톤:</span>
                          <span>감성적, 친근한</span>
                        </div>
                        <div className="flex">
                          <span className="text-gray-600 w-20">소구점:</span>
                          <span>봄 시즌, 피부 보습</span>
                        </div>
                        <div className="flex">
                          <span className="text-gray-600 w-20">배제:</span>
                          <span>의학적 표현, 과장된 효과</span>
                        </div>
                      </div>
                      <div className="mt-3 pt-3 border-t border-blue-200">
                        <p className="text-xs text-blue-700">
                          <strong>따봉학습:</strong> 유사 소재 승인 이력 32건 학습 완료
                        </p>
                      </div>
                    </div>
                  </div>
                )}

                {selectedItem.type === 'budget' && (
                  <div>
                    <h3 className="font-semibold mb-4">예산 방향 선택</h3>
                    <TimerStrip
                      waitMinutes={selectedItem.waitMinutes}
                      consequence={selectedItem.consequence}
                      urgency={selectedItem.urgency}
                    />
                    {selectedItem.choices && selectedItem.choices.length > 0 ? (
                      <BudgetChoiceSelector item={selectedItem} />
                    ) : (
                      // 기존 before/after 비교 UI 유지
                      <div className="grid grid-cols-2 gap-6">
                        <div className="border rounded-lg p-4">
                          <h4 className="font-medium text-sm mb-3">현재 배분</h4>
                          <div className="space-y-2">
                            <div className="flex justify-between">
                              <span>메타</span>
                              <span className="font-medium">₩800,000</span>
                            </div>
                            <div className="flex justify-between">
                              <span>구글</span>
                              <span className="font-medium">₩300,000</span>
                            </div>
                          </div>
                        </div>
                        <div className="border rounded-lg p-4">
                          <h4 className="font-medium text-sm mb-3">변경 후</h4>
                          <div className="space-y-2">
                            <div className="flex justify-between">
                              <span>메타</span>
                              <span className="font-medium text-red-600">₩650,000 (-150K)</span>
                            </div>
                            <div className="flex justify-between">
                              <span>구글</span>
                              <span className="font-medium text-green-600">₩450,000 (+150K)</span>
                            </div>
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                )}

                {selectedItem.type === 'report' && (
                  <div>
                    <h3 className="font-semibold mb-4">보고서 내용 확인</h3>
                    <TimerStrip
                      waitMinutes={selectedItem.waitMinutes}
                      consequence={selectedItem.consequence}
                      urgency={selectedItem.urgency}
                    />
                    <p className="text-xs text-gray-400 mb-2">
                      직접 수정할 수 있어요. 수정 내용은 다음 보고서 스타일에 반영됩니다.
                    </p>
                    <ReportEditor itemId={selectedItem.id} />
                  </div>
                )}
              </div>

              {/* 액션 버튼 */}
              {(selectedItem.status === 'pending' || selectedItem.status === 'delayed') && (
                <div className="flex gap-3 mt-6 pt-6 border-t">
                  <button
                    onClick={() => dispatch(approveItem(selectedItem.id))}
                    className="flex-1 bg-blue-600 text-white py-3 rounded-lg font-medium hover:bg-blue-700 flex items-center justify-center gap-2"
                  >
                    <CheckCircle className="w-5 h-5" />
                    승인
                  </button>
                  <button className="flex-1 bg-gray-200 text-gray-700 py-3 rounded-lg font-medium hover:bg-gray-300">
                    수정 후 승인
                  </button>
                  <button
                    onClick={() => dispatch(rejectItem({ id: selectedItem.id, reason: '조건 미충족' }))}
                    className="flex-1 bg-red-600 text-white py-3 rounded-lg font-medium hover:bg-red-700 flex items-center justify-center gap-2"
                  >
                    <XCircle className="w-5 h-5" />
                    반려
                  </button>
                </div>
              )}
            </div>
          ) : (
            <div className="flex items-center justify-center h-full text-gray-400">
              <p>항목을 선택하여 상세 정보를 확인하세요</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};