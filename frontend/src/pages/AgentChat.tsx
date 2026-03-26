import React from 'react';
import { useSelector, useDispatch } from 'react-redux';
import { RootState } from '../app/store';
import {
  sendMessage,
  confirmClarify,
  selectGateChoice,
  toggleControlMode,
  setInputValue,
  updateLayerStatus,
  updateLayerOutput,
  updateTaskStatus,
  addAiResponse,
} from '../features/agentChat/agentChatSlice';
import { Send, X, ChevronUp, Check, Circle, Loader2, AlertCircle, Wifi, WifiOff } from 'lucide-react';
import { Badge } from '../components/common/Badge';
import type { GateChoice, LayerType, ChatMessage } from '../types';
import { LayerPreview } from '../components/agentChat/preview/LayerPreview';
import { CognitivePreview } from '../components/agentChat/preview/CognitivePreview';
import { PlanningPreview } from '../components/agentChat/preview/PlanningPreview';
import { ExecutionPreview } from '../components/agentChat/preview/ExecutionPreview';
import { ResponsePreview } from '../components/agentChat/preview/ResponsePreview';
import ErrorBoundary from '../components/common/ErrorBoundary';
import { useAgentWebSocket } from '../hooks/useAgentWebSocket';
import { MessageRenderer } from '../components/agentChat/MessageRenderer';

export const AgentChat: React.FC = () => {
  const dispatch = useDispatch();
  const { sendMessage: sendWsMessage } = useAgentWebSocket();
  const {
    messages,
    todos,
    tasks,
    logs,
    controlMode,
    inputValue,
    layers,
    wsConnected,
    currentLayer,
  } = useSelector((state: RootState) => state.agentChat);

  const [expandedLayers, setExpandedLayers] = React.useState<Record<LayerType, boolean>>({
    cognitive: false,
    planning: false,
    execution: true,
    response: false,
  });
  const [chatPanelWidth, setChatPanelWidth] = React.useState(30); // 채팅 패널 너비 퍼센트
  const [taskPanelWidth, setTaskPanelWidth] = React.useState(40); // 작업 패널 너비 퍼센트
  const [isResizingChat, setIsResizingChat] = React.useState(false);
  const [isResizingTask, setIsResizingTask] = React.useState(false);

  // 첫 번째 리사이저 핸들러 (채팅 패널)
  const handleChatResizeStart = (e: React.MouseEvent) => {
    e.preventDefault();
    setIsResizingChat(true);
  };

  // 두 번째 리사이저 핸들러 (작업 패널)
  const handleTaskResizeStart = (e: React.MouseEvent) => {
    e.preventDefault();
    setIsResizingTask(true);
  };

  // 채팅 패널 리사이즈
  React.useEffect(() => {
    const handleMouseMove = (e: MouseEvent) => {
      if (!isResizingChat) return;

      const newWidth = (e.clientX / window.innerWidth) * 100;
      // 채팅 패널 최대 너비를 50%로 증가
      if (newWidth >= 20 && newWidth <= 50) {
        setChatPanelWidth(newWidth);
        // 작업 패널과 미리보기 패널의 최소 너비 보장 (각각 최소 20%)
        const remainingWidth = 100 - newWidth;
        const minOtherPanelsWidth = 40; // 작업(20%) + 미리보기(20%)

        if (remainingWidth < minOtherPanelsWidth) {
          // 남은 공간이 부족하면 채팅 패널 크기 제한
          setChatPanelWidth(60); // 최대 60%까지만 허용
        } else {
          // 작업 패널이 너무 크면 자동 조정
          const maxTaskWidth = remainingWidth - 20; // 미리보기 최소 20% 보장
          if (taskPanelWidth > maxTaskWidth) {
            setTaskPanelWidth(maxTaskWidth);
          }
        }
      }
    };

    const handleMouseUp = () => {
      setIsResizingChat(false);
    };

    if (isResizingChat) {
      document.addEventListener('mousemove', handleMouseMove);
      document.addEventListener('mouseup', handleMouseUp);
      document.body.style.userSelect = 'none';
      document.body.style.cursor = 'col-resize';
    }

    return () => {
      document.removeEventListener('mousemove', handleMouseMove);
      document.removeEventListener('mouseup', handleMouseUp);
      if (!isResizingTask) {
        document.body.style.userSelect = '';
        document.body.style.cursor = '';
      }
    };
  }, [isResizingChat, taskPanelWidth]);

  // 작업 패널 리사이즈
  React.useEffect(() => {
    const handleMouseMove = (e: MouseEvent) => {
      if (!isResizingTask) return;

      const totalUsedWidth = (e.clientX / window.innerWidth) * 100;
      const newTaskWidth = totalUsedWidth - chatPanelWidth;
      const previewWidth = 100 - chatPanelWidth - newTaskWidth;

      // 작업 패널 너비 제한: 최소 20%, 미리보기 패널도 최소 20% 보장
      if (newTaskWidth >= 20 && previewWidth >= 20) {
        setTaskPanelWidth(newTaskWidth);
      }
    };

    const handleMouseUp = () => {
      setIsResizingTask(false);
    };

    if (isResizingTask) {
      document.addEventListener('mousemove', handleMouseMove);
      document.addEventListener('mouseup', handleMouseUp);
      document.body.style.userSelect = 'none';
      document.body.style.cursor = 'col-resize';
    }

    return () => {
      document.removeEventListener('mousemove', handleMouseMove);
      document.removeEventListener('mouseup', handleMouseUp);
      if (!isResizingChat) {
        document.body.style.userSelect = '';
        document.body.style.cursor = '';
      }
    };
  }, [isResizingTask, chatPanelWidth]);

  const handleSendMessage = () => {
    if (inputValue.trim()) {
      // Redux에 메시지 추가
      dispatch(sendMessage(inputValue));

      // 백엔드로 메시지 전송
      sendWsMessage(inputValue);

      // 시뮬레이션: 작업 실행 및 레이어 진행
      simulateAgentExecution(inputValue);
    }
  };

  const simulateAgentExecution = (message: string) => {
    // Note: tasks will be created by sendMessage action, we just update their status here
    // Layer 1: Cognitive (0-2초)
    setTimeout(() => {
      dispatch(updateLayerStatus({ layer: 'cognitive', status: 'running' }));
      dispatch(updateTaskStatus({ id: 't1', status: 'running' }));
    }, 500);

    setTimeout(() => {
      dispatch(updateTaskStatus({ id: 't1', status: 'done' }));
      dispatch(updateTaskStatus({ id: 't2', status: 'running' }));
    }, 1500);

    setTimeout(() => {
      dispatch(updateTaskStatus({ id: 't2', status: 'done' }));
      dispatch(updateLayerStatus({ layer: 'cognitive', status: 'completed' }));
      dispatch(updateLayerOutput({
        layer: 'cognitive',
        output: {
          originalInput: message,
          correctedInput: null,
          intentAnalysis: {
            action: message.includes('분석') ? '분석' : message.includes('생성') || message.includes('만들') ? '생성' : '최적화',
            target: message.includes('성과') ? '캠페인 성과' : message.includes('소재') ? '광고 소재' : message.includes('예산') ? '예산 배분' : '타겟 오디언스',
            context: '마케팅 캠페인'
          },
          contextDetected: ['광고', '마케팅', '캠페인'],
          confidence: 0.95
        }
      }));
    }, 2500);

    // Layer 2: Planning (2.5-4초)
    setTimeout(() => {
      try {
        dispatch(updateLayerStatus({ layer: 'planning', status: 'running' }));
        dispatch(updateTaskStatus({ id: 't3', status: 'running' }));
      } catch (error) {
        console.error('Error in planning layer start:', error);
      }
    }, 2500);

    setTimeout(() => {
      try {
        dispatch(updateTaskStatus({ id: 't3', status: 'done' }));
        dispatch(updateTaskStatus({ id: 't4', status: 'running' }));
      } catch (error) {
        console.error('Error in planning layer middle:', error);
      }
    }, 3500);

    setTimeout(() => {
      try {
        dispatch(updateTaskStatus({ id: 't4', status: 'done' }));
        dispatch(updateLayerStatus({ layer: 'planning', status: 'completed' }));
        dispatch(updateLayerOutput({
          layer: 'planning',
          output: {
            selectedAgents: ['분석 에이전트', '최적화 에이전트', '보고 에이전트'],
            executionPlan: {
              type: 'sequential',
              steps: ['데이터 수집 및 전처리', '성과 지표 분석', '최적화 제안 도출', '리포트 생성']
            },
            hitlRequired: message.includes('소재') ? ['소재 승인'] : [],
            estimatedTime: '약 2분'
          }
        }));
      } catch (error) {
        console.error('Error in planning layer complete:', error);
      }
    }, 4000);

    // Layer 3: Execution (4-6초)
    setTimeout(() => {
      try {
        dispatch(updateLayerStatus({ layer: 'execution', status: 'running' }));
        dispatch(updateTaskStatus({ id: 't5', status: 'running' }));
      } catch (error) {
        console.error('Error in execution layer start:', error);
      }
    }, 4000);

    setTimeout(() => {
      try {
        dispatch(updateTaskStatus({ id: 't5', status: 'done' }));
        dispatch(updateTaskStatus({ id: 't6', status: 'running' }));
      } catch (error) {
        console.error('Error in execution layer middle:', error);
      }
    }, 5000);

    setTimeout(() => {
      try {
        dispatch(updateTaskStatus({ id: 't6', status: 'done' }));
        dispatch(updateLayerStatus({ layer: 'execution', status: 'completed' }));
        dispatch(updateLayerOutput({
          layer: 'execution',
          output: {
            steps: {
              'data_collection': {
                status: 'completed' as const,
                startTime: new Date(Date.now() - 5000).toISOString(),
                endTime: new Date(Date.now() - 4000).toISOString(),
                result: '데이터 수집 완료'
              },
              'analysis': {
                status: 'completed' as const,
                startTime: new Date(Date.now() - 4000).toISOString(),
                endTime: new Date(Date.now() - 2000).toISOString(),
                result: '분석 완료'
              },
              'optimization': {
                status: 'completed' as const,
                startTime: new Date(Date.now() - 2000).toISOString(),
                endTime: new Date().toISOString(),
                result: '최적화 완료'
              }
            },
            totalSteps: 3,
            metrics: {
              executionTime: '6초',
              resourceUsage: '낮음',
              successRate: '100%'
            }
          }
        }));
      } catch (error) {
        console.error('Error in execution layer complete:', error);
      }
    }, 6000);

    // Layer 4: Response (6.5-8초) - 타이밍 조정
    setTimeout(() => {
      try {
        dispatch(updateLayerStatus({ layer: 'response', status: 'running' }));
        // Response 레이어는 새로운 태스크를 만들지 않음 (이미 모든 태스크 완료)
      } catch (error) {
        console.error('Error in response layer start:', error);
      }
    }, 6500);

    setTimeout(() => {
      try {
        // Response 레이어 완료
        dispatch(updateLayerStatus({ layer: 'response', status: 'completed' }));

        // Response layer output 추가
        dispatch(updateLayerOutput({
          layer: 'response',
          output: {
            outputType: 'text' as const,
            format: 'markdown',
            data: generateAIResponse(message),
            preview: null,
            metadata: {
              generatedAt: new Date().toISOString(),
              tokens: 450,
              model: 'claude-3'
            }
          }
        }));

        // AI 응답 추가
        const aiResponse: ChatMessage = {
          id: `msg-${Date.now()}`,
          role: 'assistant',
          cardType: 'text',
          content: generateAIResponse(message),
          timestamp: new Date().toLocaleTimeString('ko-KR', { hour: '2-digit', minute: '2-digit' }),
        };
        dispatch(addAiResponse(aiResponse));
      } catch (error) {
        console.error('Error in response layer complete:', error);
      }
    }, 8000);  // 8초로 조정하여 Response가 running 상태를 유지한 후 완료되도록 함
  };

  // OpenAI API를 시뮬레이션하는 함수 (실제로는 API 호출이 필요)
  const generateAIResponse = (message: string): string => {
    const msg = message.toLowerCase();

    if (msg.includes('성과') && msg.includes('분석')) {
      return `📊 **핵심 요약**
> 이번 달 캠페인 성과가 전반적으로 개선되었으며, 특히 네이버 채널에서 우수한 성과를 보이고 있습니다.

### 📈 분석 결과

**1. 주요 지표**
- **통합 ROAS**: 385% 🟢 (전월 대비 +12%p)
- **총 광고비**: ₩21,400,000 (예산 대비 71%)
- **전환 수**: 2,471건 (목표 대비 63%)
- **평균 CPA**: ₩8,664 (업종 평균 대비 -31%)

**2. 채널별 성과**

| 채널 | ROAS | CPA | CTR | 상태 |
|------|------|-----|-----|------|
| 네이버 | **421%** | ₩7,100 | 3.2% | 🟢 우수 |
| 카카오 | 298% | ₩11,400 | 2.1% | 🟡 보통 |
| 메타 | 201% | ₩18,200 | 1.4% | 🔴 개선필요 |
| 구글 | **510%** | ₩5,800 | 5.1% | 🟢 최우수 |

### 💡 인사이트 및 제안

1. **즉시 조치 필요** 🚨
   - 메타 소재 교체 (Frequency 4.7 초과)
   - 카카오 예산 소진율 85% → 증액 검토

2. **성장 기회**
   - 구글 예산 +₩150,000 시 전환 +18% 예상
   - 네이버 성공 소재 확대 적용 가능

### 🎯 다음 단계
- [ ] 메타 소재 교체 승인
- [ ] 구글 예산 증액 검토
- [ ] 주간 리포트 생성`;
    } else if (msg.includes('소재') && (msg.includes('만들') || msg.includes('생성'))) {
      return `📊 **핵심 요약**
> 타겟 오디언스와 과거 성과 데이터를 기반으로 네이버 검색 광고 소재 3종을 생성했습니다.

### 🎨 생성된 소재

**1. 소재 세트 정보**

| 구분 | 내용 |
|------|------|
| **채널** | 네이버 검색 광고 |
| **규격** | 제목 25자, 설명 45자 |
| **타겟** | 25-34세 여성, 스킨케어 관심층 |
| **생성 방식** | GPT-4 기반 자동 생성 |

**2. 생성 결과**

**소재 A - "봄맞이 스킨케어 특가"**
- 제목: 건조한 봄, 수분 가득 토너 세트
- 설명: 3월 한정! 토너+에센스 세트 최대 40% 할인. 무료배송+샘플 증정
- **예상 CTR**: 4.2% 🟢
- **예상 CVR**: 3.1%

**소재 B - "신제품 런칭 이벤트"**
- 제목: 신제품 출시! 비타민C 앰플
- 설명: 리뷰 작성 시 정품 증정! 피부 톤업 효과 임상시험 완료
- **예상 CTR**: 3.8% 🟡
- **예상 CVR**: 2.8%

**소재 C - "한정 수량 세일"**
- 제목: [오늘까지] 베스트 토너 1+1
- 설명: 재고 소진 시 종료! 구매 고객 전원 마스크팩 5매 증정
- **예상 CTR**: 4.5% 🟢
- **예상 CVR**: 3.5%

### 📊 A/B 테스트 계획

| 항목 | 설정값 |
|------|--------|
| 테스트 기간 | 7일 |
| 예산 배분 | 균등 (33.3%씩) |
| 최소 노출수 | 10,000회 |
| 신뢰 수준 | 95% |

### 🎯 다음 단계
- [ ] HITL 승인 대기 (예상 소요시간: 30분)
- [ ] 키워드 매칭 설정
- [ ] 입찰가 자동 최적화 활성화`;
    } else if (msg.includes('예산') && (msg.includes('재배분') || msg.includes('추천'))) {
      return `📊 **핵심 요약**
> 채널별 성과 데이터 분석을 통해 예산 재배분 최적화안을 도출했습니다. ROAS 63%p 개선 가능합니다.

### 💰 예산 재배분 제안

**1. 현재 vs 제안 비교**

| 채널 | 현재 예산 | 제안 예산 | 변경액 | 근거 |
|------|-----------|-----------|--------|------|
| 네이버 | ₩1,000,000 | ₩900,000 | 🔴 -₩100,000 | 포화 상태 도달 |
| 카카오 | ₩600,000 | ₩600,000 | - | 현상 유지 |
| 메타 | ₩700,000 | ₩500,000 | 🔴 -₩200,000 | CTR 급락, 소재 피로도 |
| 구글 | ₩300,000 | ₩600,000 | 🟢 +₩300,000 | 최고 효율, 확장 가능 |

**2. 예상 성과 변화**

| 지표 | 현재 | 예상 | 개선 |
|------|------|------|------|
| **전체 ROAS** | 385% | 448% | **+63%p** 🟢 |
| **월간 전환수** | 3,920건 | 3,972건 | +52건 |
| **평균 CPA** | ₩8,664 | ₩7,320 | -₩1,344 |
| **예상 수익** | ₩10,010,000 | ₩12,150,000 | **+₩2,140,000** |

### 📈 시뮬레이션 분석

**최적화 근거**
1. **구글 채널**: 현재 ROAS 510%, 예산 대비 포화도 42% → 확장 여력 충분
2. **메타 채널**: Frequency 4.7, CTR 1.4% → 소재 교체 전까지 축소
3. **네이버 채널**: 예산 소진율 98%, 한계 효율 도달

**리스크 평가**
- 위험도: **낮음** 🟢
- 과거 유사 조정 시 성공률: 87%
- 예상 소요 기간: 3-5일 내 안정화

### 🎯 실행 계획

1. **즉시 실행** (D+0)
   - 구글 일예산 상향 조정
   - 메타 캠페인 일시정지 후 재설정

2. **단계적 적용** (D+1~3)
   - 네이버 키워드 입찰가 5% 하향
   - 성과 모니터링 및 미세 조정

3. **검증** (D+7)
   - 주간 성과 리뷰
   - 추가 최적화 포인트 도출`;
    } else if (msg.includes('타겟') && msg.includes('분석')) {
      return `✅ 타겟 오디언스 분석이 완료되었습니다.

🎯 현재 타겟 성과:
• 25-34세 여성: ROAS 512% (최우수)
• 35-44세 여성: ROAS 298% (양호)
• 25-34세 남성: ROAS 201% (개선 필요)

💡 신규 타겟 제안:
1. "스킨케어 관심 20대 후반 여성"
   - 예상 CTR: 5.2%
   - 추천 메시지: "첫 주름 예방"

2. "럭셔리 관심 30대 직장인"
   - 예상 CTR: 4.8%
   - 추천 메시지: "프리미엄 성분"

타겟 설정을 변경하시겠습니까?`;
    } else {
      // 기본 응답 - 더 구조화된 형식으로
      return `📊 **응답 완료**
> 요청하신 "${message}"에 대한 분석을 완료했습니다.

### 📋 처리 내용

**수행된 작업**
- 데이터 수집 및 분석 완료
- 인사이트 도출 완료
- 최적화 방안 검토 완료

### 💡 주요 발견사항

1. **현재 상태 분석**
   - 전반적인 캠페인 성과는 안정적입니다
   - 일부 채널에서 개선 기회가 발견되었습니다

2. **추천 액션**
   - 성과가 우수한 채널의 예산 증액 검토
   - 저효율 키워드/타겟 제외 처리

### 🎯 다음 단계

추가 분석이 필요하시면 다음 중 선택해주세요:
- [ ] 상세 채널별 분석
- [ ] 소재 성과 분석
- [ ] 타겟 오디언스 분석
- [ ] 예산 최적화 시뮬레이션`;
    }
  };

  const getTaskStatusIcon = (status: string) => {
    switch (status) {
      case 'done':
        return <Check className="w-4 h-4 text-success" />;
      case 'running':
        return <Loader2 className="w-4 h-4 text-accent animate-spin" />;
      default:
        return <Circle className="w-4 h-4 text-gray-400" />;
    }
  };

  return (
    <ErrorBoundary>
      <div className="h-full flex">
        {/* Chat Panel */}
        <div
          className="bg-gray-50 border-r border-gray-200 flex flex-col h-full"
          style={{ width: `${chatPanelWidth}%` }}
        >
          <div className="px-6 py-4 bg-white border-b border-gray-200 flex items-center justify-between">
            <h3 className="font-semibold">ADALLPIN Agent</h3>
            <div className="flex items-center gap-2">
              <div className="w-2 h-2 bg-success rounded-full" />
              <span className="text-xs text-success font-medium">Connected</span>
            </div>
          </div>

          {/* Control Mode */}
          {controlMode && (
            <div className="bg-success-bg border-b border-success">
              <div
                className="px-4 py-3 bg-success-bg flex items-center justify-between cursor-pointer"
                onClick={() => dispatch(toggleControlMode())}
              >
                <div>
                  <h4 className="font-semibold text-success-dark">Control Mode</h4>
                  <p className="text-xs text-success mt-1">HITL 승인 대기 중</p>
                </div>
                <ChevronUp className="w-4 h-4 text-success-dark" />
              </div>
              <div className="p-4 space-y-2">
                {todos.map((todo, index) => (
                  <div key={todo.id} className="flex items-center gap-2">
                    <span className="text-xs text-gray-500 w-4">{index + 1}</span>
                    {todo.status === 'done' ? (
                      <Check className="w-4 h-4 text-success" />
                    ) : todo.status === 'running' ? (
                      <Loader2 className="w-4 h-4 text-accent animate-spin" />
                    ) : (
                      <Circle className="w-4 h-4 text-gray-400" />
                    )}
                    <span className={`text-sm flex-1 ${
                      todo.status === 'done' ? 'line-through text-gray-400' : ''
                    }`}>
                      {todo.label}
                    </span>
                    {todo.tags.map(tag => (
                      <Badge key={tag} variant="info" size="sm">{tag}</Badge>
                    ))}
                    {todo.requiresHitl && (
                      <AlertCircle className="w-4 h-4 text-warning" />
                    )}
                  </div>
                ))}
                <div className="flex gap-2 mt-4">
                  <button className="flex-1 px-3 py-2 bg-white border border-gray-300 rounded text-sm">
                    취소
                  </button>
                  <button className="flex-1 px-3 py-2 bg-success text-white rounded text-sm hover:bg-success-dark">
                    승인 & 재개
                  </button>
                </div>
              </div>
            </div>
          )}

          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-4 space-y-3">
            {messages.map(message => {
              // ClarifyCard — 시작 전 방향 확인
              if (message.cardType === 'clarify' && message.clarifyPlan) {
                const plan = message.clarifyPlan;
                return (
                  <div key={message.id} className="bg-info-bg border border-info rounded-xl p-3 max-w-[95%]">
                    <p className="text-xs font-semibold text-accent uppercase tracking-wide mb-2">
                      🤔 이렇게 이해했어요 — 맞나요?
                    </p>
                    <p className="text-sm font-semibold mb-2">{plan.summary}</p>
                    <div className="bg-white/70 rounded-lg p-2 mb-3 space-y-1">
                      {plan.steps.map((step, i) => (
                        <p key={i} className="text-xs text-gray-600 flex gap-2">
                          <span className="text-accent font-semibold flex-shrink-0">{i + 1}</span>
                          {step}
                        </p>
                      ))}
                    </div>
                    <div className="flex gap-2">
                      <button
                        onClick={() => dispatch(confirmClarify())}
                        className="px-3 py-1.5 bg-accent text-white text-xs rounded-lg font-semibold hover:bg-accent"
                      >
                        맞아, 시작해
                      </button>
                      <button className="px-3 py-1.5 border border-gray-300 text-xs rounded-lg text-gray-600 hover:bg-gray-50">
                        수정할게
                      </button>
                    </div>
                  </div>
                );
              }

              // GateCard — 중간 갈림길 선택
              if (message.cardType === 'gate' && message.gateChoices) {
                return (
                  <div key={message.id} className="bg-warning-bg border border-warning rounded-xl p-3 max-w-[95%]">
                    <div className="flex items-center gap-2 mb-2">
                      <div className="w-2 h-2 rounded-full bg-warning animate-pulse" />
                      <p className="text-xs font-semibold text-warning-dark uppercase tracking-wide">
                        잠깐 — 방향 결정이 필요해요
                      </p>
                    </div>
                    <p className="text-sm font-semibold mb-3 whitespace-pre-line">{message.gateQuestion}</p>
                    <div className="grid grid-cols-2 gap-2 mb-3">
                      {message.gateChoices.map((choice: GateChoice) => (
                        <button
                          key={choice.id}
                          onClick={() => dispatch(selectGateChoice({ choiceLabel: choice.label }))}
                          className={`p-2 rounded-lg border text-left hover:border-success hover:bg-success-bg transition-colors ${
                            choice.effectType === 'good'
                              ? 'border-success bg-success-bg/50'
                              : 'border-gray-200 bg-white'
                          }`}
                        >
                          <p className="text-xs font-semibold mb-1">{choice.label}</p>
                          <p className="text-xs text-gray-400 mb-1">{choice.subLabel}</p>
                          <p className={`text-xs ${
                            choice.effectType === 'good' ? 'text-success' :
                            choice.effectType === 'warn' ? 'text-warning' : 'text-gray-500'
                          }`}>
                            {choice.effect}
                          </p>
                        </button>
                      ))}
                    </div>
                    <p className="text-xs text-gray-400 text-right cursor-pointer hover:text-gray-600">
                      선택 없이 AI 판단으로 진행 →
                    </p>
                  </div>
                );
              }

              // 일반 텍스트 버블 - Assistant는 MessageRenderer 사용
              return (
                <div
                  key={message.id}
                  className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}
                >
                  <div className={`max-w-[80%] rounded-lg ${
                    message.role === 'user' ? 'bg-accent text-white px-4 py-2' : 'bg-white'
                  }`}>
                    {message.role === 'assistant' ? (
                      <div className="px-4 py-3">
                        <MessageRenderer content={message.content || ''} />
                        <p className="text-xs text-gray-400 mt-3">
                          {message.timestamp}
                        </p>
                      </div>
                    ) : (
                      <>
                        <p className="text-sm whitespace-pre-line">{message.content}</p>
                        <p className="text-xs mt-1 opacity-80">
                          {message.timestamp}
                        </p>
                      </>
                    )}
                  </div>
                </div>
              );
            })}
          </div>

          {/* Input */}
          <div className="p-4 bg-white border-t border-gray-200">
            {/* Example Questions */}
            <div className="mb-3 flex gap-2 flex-wrap">
              <button
                onClick={() => {
                  dispatch(setInputValue('이번 달 성과를 분석하고 개선점을 찾아줘'));
                  setTimeout(handleSendMessage, 100);
                }}
                className="px-3 py-1.5 bg-gray-100 text-gray-700 rounded-full text-xs hover:bg-gray-200 transition-colors"
              >
                📊 성과 분석 요청
              </button>
              <button
                onClick={() => {
                  dispatch(setInputValue('네이버 소재 3종 새로 만들어줘'));
                  setTimeout(handleSendMessage, 100);
                }}
                className="px-3 py-1.5 bg-gray-100 text-gray-700 rounded-full text-xs hover:bg-gray-200 transition-colors"
              >
                🎨 소재 생성
              </button>
              <button
                onClick={() => {
                  dispatch(setInputValue('예산 재배분 추천해줘'));
                  setTimeout(handleSendMessage, 100);
                }}
                className="px-3 py-1.5 bg-gray-100 text-gray-700 rounded-full text-xs hover:bg-gray-200 transition-colors"
              >
                💰 예산 최적화
              </button>
              <button
                onClick={() => {
                  dispatch(setInputValue('타겟 오디언스 분석해줘'));
                  setTimeout(handleSendMessage, 100);
                }}
                className="px-3 py-1.5 bg-gray-100 text-gray-700 rounded-full text-xs hover:bg-gray-200 transition-colors"
              >
                🎯 타겟 분석
              </button>
            </div>
            <div className="flex gap-2">
              <input
                type="text"
                value={inputValue}
                onChange={(e) => dispatch(setInputValue(e.target.value))}
                onKeyDown={(e) => e.key === 'Enter' && handleSendMessage()}
                placeholder="무엇을 도와드릴까요?"
                className="flex-1 px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-accent"
              />
              <button
                onClick={() => dispatch(setInputValue(''))}
                className="p-2 text-gray-400 hover:text-gray-600"
              >
                <X className="w-5 h-5" />
              </button>
              <button
                onClick={handleSendMessage}
                className="p-2 bg-accent text-white rounded-lg hover:bg-accent"
              >
                <Send className="w-5 h-5" />
              </button>
            </div>
          </div>
        </div>

        {/* First Resizer - 채팅과 작업 패널 사이 */}
        <div
          className={`w-1 bg-gray-300 hover:bg-accent transition-colors relative cursor-col-resize ${
            isResizingChat ? 'bg-accent' : ''
          }`}
          onMouseDown={handleChatResizeStart}
        >
          <div className="absolute inset-y-0 left-[-2px] right-[-2px] z-10" />
        </div>

        {/* Task Panel - TODO List */}
        <div
          className="bg-white flex flex-col h-full"
          style={{ width: `${taskPanelWidth}%` }}
        >
          <div className="px-6 py-4 border-b border-gray-200">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <h3 className="font-semibold">작업 내용</h3>
                <span className={`text-sm font-medium ${
                  tasks.every(t => t.status === 'done') ? 'text-success-dark' : 'text-gray-600'
                }`}>
                  ({tasks.filter(t => t.status === 'done').length}/{tasks.length})
                  {tasks.every(t => t.status === 'done') ? ' 완료' :
                   tasks.some(t => t.status === 'running') ? ' 진행 중' : ' 대기 중'}
                </span>
                <span className="text-sm text-gray-500">
                  {tasks.length > 0 ? Math.round((tasks.filter(t => t.status === 'done').length / tasks.length) * 100) : 0}%
                </span>
              </div>
              <div className="w-48">
                <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
                  <div className={`h-full rounded-full transition-all duration-500 ease-out ${
                    tasks.every(t => t.status === 'done') ? 'bg-success' : 'bg-accent'
                  }`}
                    style={{ width: `${tasks.length > 0 ? (tasks.filter(t => t.status === 'done').length / tasks.length) * 100 : 0}%` }}
                  />
                </div>
              </div>
            </div>
          </div>

          <div className="flex-1 overflow-y-auto p-6">
            {/* 모든 Task를 순서대로 표시 (레이어 제목 없이) */}
            <div className="space-y-2">
              {tasks.map(task => (
                <div
                  key={task.id}
                  className={`flex items-start gap-3 p-3 rounded-lg transition-all ${
                    task.status === 'running' ? 'bg-info-bg border border-info' :
                    task.status === 'done' ? 'opacity-60' : ''
                  }`}
                >
                  <div className="pt-1">
                    {getTaskStatusIcon(task.status)}
                  </div>
                  <div className="flex-1">
                    <div className="flex items-center gap-2 mb-1">
                      {task.tags.map(tag => (
                        <span
                          key={tag}
                          className={`text-xs px-2 py-0.5 rounded font-medium ${
                            tag === 'API' ? 'bg-info-bg text-accent' :
                            tag === '연동' ? 'bg-success-bg text-success-dark' :
                            tag === '데이터' ? 'bg-indigo-100 text-indigo-700' :
                            tag === '수집' ? 'bg-purple-100 text-purple-700' :
                            tag === '분석' ? 'bg-warning-bg text-warning-dark' :
                            tag === 'AI' ? 'bg-danger-bg text-danger-dark' :
                            tag === '진단' ? 'bg-pink-100 text-pink-700' :
                            tag === '가이드' ? 'bg-emerald-100 text-emerald-700' :
                            tag === '타겟팅' ? 'bg-cyan-100 text-cyan-700' :
                            tag === '트렌드' ? 'bg-orange-100 text-orange-700' :
                            tag === '생성' ? 'bg-yellow-100 text-yellow-700' :
                            tag === '검증' ? 'bg-lime-100 text-lime-700' :
                            tag === '승인' ? 'bg-teal-100 text-teal-700' :
                            tag === '배포' ? 'bg-violet-100 text-violet-700' :
                            'bg-gray-100 text-gray-700'
                          }`}
                        >
                          {tag}
                        </span>
                      ))}
                    </div>
                    <p className={`text-sm ${task.status === 'done' ? 'text-gray-500' : ''}`}>
                      {task.index}. {task.label}
                    </p>
                    {task.result && (
                      <p className="text-xs text-gray-400 mt-1">→ {task.result}</p>
                    )}
                  </div>
                </div>
              ))}

              {/* HITL 알림 */}
              {layers.execution.status === 'waiting_hitl' && (
                <div className="mt-4 p-3 bg-warning-bg border border-warning rounded-lg">
                  <div className="flex items-center gap-2">
                    <AlertCircle className="w-4 h-4 text-warning" />
                    <span className="text-sm font-medium text-warning-dark">HITL 승인 대기 중</span>
                  </div>
                  <p className="text-xs text-warning-dark mt-1">
                    생성된 소재 3종이 HITL 센터에서 승인 대기 중입니다.
                  </p>
                  <button
                    onClick={() => window.location.href = '/hitl'}
                    className="mt-2 px-3 py-1 bg-warning text-white text-xs rounded-lg hover:bg-warning-dark"
                  >
                    HITL 센터로 이동 →
                  </button>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Second Resizer - 작업과 미리보기 패널 사이 */}
        <div
          className={`w-1 bg-gray-300 hover:bg-accent transition-colors relative cursor-col-resize ${
            isResizingTask ? 'bg-accent' : ''
          }`}
          onMouseDown={handleTaskResizeStart}
        >
          <div className="absolute inset-y-0 left-[-2px] right-[-2px] z-10" />
        </div>

        {/* Layer Preview Panel */}
        <div
          className="bg-gray-50 flex flex-col h-full"
          style={{ width: `${100 - chatPanelWidth - taskPanelWidth}%` }}
        >
          <div className="px-6 py-4 bg-white border-b border-gray-200">
            <div className="flex items-center justify-between">
              <h3 className="font-semibold">단계별 결과 미리보기</h3>
              <div className="flex items-center gap-2">
                {wsConnected ? (
                  <div className="flex items-center gap-1 text-xs text-success">
                    <Wifi className="w-3 h-3" />
                    <span>연결됨</span>
                  </div>
                ) : (
                  <div className="flex items-center gap-1 text-xs text-gray-400">
                    <WifiOff className="w-3 h-3" />
                    <span>연결 대기</span>
                  </div>
                )}
              </div>
            </div>
          </div>

          <div className="flex-1 overflow-y-auto p-4 space-y-3">
            {/* Cognitive Layer */}
            <ErrorBoundary>
              {layers.cognitive && (
                <LayerPreview
                  layer="cognitive"
                  status={layers.cognitive.status}
                  expanded={expandedLayers.cognitive || currentLayer === 'cognitive'}
                  onToggle={() => setExpandedLayers(prev => ({ ...prev, cognitive: !prev.cognitive }))}
                >
                  <CognitivePreview data={layers.cognitive.output} />
                </LayerPreview>
              )}
            </ErrorBoundary>

            {/* Planning Layer */}
            <ErrorBoundary>
              {layers.planning && (
                <LayerPreview
                  layer="planning"
                  status={layers.planning.status}
                  expanded={expandedLayers.planning || currentLayer === 'planning'}
                  onToggle={() => setExpandedLayers(prev => ({ ...prev, planning: !prev.planning }))}
                >
                  <PlanningPreview data={layers.planning.output} />
                </LayerPreview>
              )}
            </ErrorBoundary>

            {/* Execution Layer */}
            <ErrorBoundary>
              {layers.execution && (
                <LayerPreview
                  layer="execution"
                  status={layers.execution.status}
                  expanded={expandedLayers.execution || currentLayer === 'execution'}
                  onToggle={() => setExpandedLayers(prev => ({ ...prev, execution: !prev.execution }))}
                >
                  <ExecutionPreview data={layers.execution.output} />
                </LayerPreview>
              )}
            </ErrorBoundary>

            {/* Response Layer */}
            <ErrorBoundary>
              {layers.response && (
                <LayerPreview
                  layer="response"
                  status={layers.response.status}
                  expanded={expandedLayers.response || currentLayer === 'response'}
                  onToggle={() => setExpandedLayers(prev => ({ ...prev, response: !prev.response }))}
                >
                  <ResponsePreview data={layers.response.output} />
                </LayerPreview>
              )}
            </ErrorBoundary>
          </div>
        </div>
      </div>
    </ErrorBoundary>
  );
};