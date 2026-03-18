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
import { Send, X, ChevronDown, ChevronUp, Check, Circle, Loader2, AlertCircle, Wifi, WifiOff } from 'lucide-react';
import { Badge } from '../components/common/Badge';
import type { GateChoice, LayerType, ChatMessage } from '../types';
import { LayerPreview } from '../components/agentChat/preview/LayerPreview';
import { CognitivePreview } from '../components/agentChat/preview/CognitivePreview';
import { PlanningPreview } from '../components/agentChat/preview/PlanningPreview';
import { ExecutionPreview } from '../components/agentChat/preview/ExecutionPreview';
import { ResponsePreview } from '../components/agentChat/preview/ResponsePreview';
import ErrorBoundary from '../components/common/ErrorBoundary';
import { useAgentWebSocket } from '../hooks/useAgentWebSocket';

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

  const [showLogs, setShowLogs] = React.useState(false);
  const [expandedLayers, setExpandedLayers] = React.useState<Record<LayerType, boolean>>({
    cognitive: false,
    planning: false,
    execution: true,
    response: false,
  });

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

    // Layer 4: Response (6-7초)
    setTimeout(() => {
      try {
        dispatch(updateLayerStatus({ layer: 'response', status: 'running' }));
        // Just try to update t6 or t7 if they exist
        dispatch(updateTaskStatus({ id: 't6', status: 'running' }));
      } catch (error) {
        console.error('Error in response layer start:', error);
      }
    }, 6000);

    setTimeout(() => {
      try {
        // Mark remaining tasks as done
        ['t1', 't2', 't3', 't4', 't5', 't6', 't7'].forEach(taskId => {
          try {
            dispatch(updateTaskStatus({ id: taskId, status: 'done' }));
          } catch (e) {
            // Ignore if task doesn't exist
          }
        });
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
    }, 7000);
  };

  const generateAIResponse = (message: string): string => {
    const msg = message.toLowerCase();
    if (msg.includes('성과') && msg.includes('분석')) {
      return `✅ 이번 달 성과 분석이 완료되었습니다.

📊 주요 발견사항:
• ROAS가 지난달 대비 12% 상승 (385%)
• 네이버 채널이 가장 높은 효율 (ROAS 421%)
• 메타 광고 CTR 급락 구간 발견 (1.4%)

💡 개선 제안:
1. 메타 소재 #M-04 즉시 교체 필요
2. 구글 예산 15만원 증액 시 전환 +18% 예상
3. 카카오 야간 노출 증대 필요

상세 리포트를 대시보드에서 확인하실 수 있습니다.`;
    } else if (msg.includes('소재') && (msg.includes('만들') || msg.includes('생성'))) {
      return `✅ 네이버 소재 3종 생성이 완료되었습니다.

🎨 생성된 소재:
1. "봄맞이 특가" - CTR 예상 4.2%
2. "신제품 출시" - CTR 예상 3.8%
3. "한정 할인" - CTR 예상 4.5%

📝 다음 단계:
• HITL 승인 대기 중 (승인 센터에서 확인)
• A/B 테스트 자동 세팅 완료
• 승인 후 즉시 게재 가능

[HITL 센터로 이동 →]`;
    } else if (msg.includes('예산') && (msg.includes('재배분') || msg.includes('추천'))) {
      return `✅ 예산 재배분 분석이 완료되었습니다.

💰 최적 배분안:
• 네이버: 100만원 → 90만원 (-10만원)
• 카카오: 60만원 (유지)
• 메타: 70만원 → 50만원 (-20만원)
• 구글: 30만원 → 60만원 (+30만원)

📈 예상 효과:
• 전체 ROAS: 385% → 448% (+63%p)
• 예상 전환 증가: +52건
• ROI 개선: +2,140,000원

승인하시면 즉시 적용됩니다. [승인하기 →]`;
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
      return `✅ 요청하신 작업이 완료되었습니다.

분석 결과와 제안사항을 확인해주세요.
추가로 도움이 필요하시면 말씀해주세요.`;
    }
  };

  const getTaskStatusIcon = (status: string) => {
    switch (status) {
      case 'done':
        return <Check className="w-4 h-4 text-green-600" />;
      case 'running':
        return <Loader2 className="w-4 h-4 text-blue-600 animate-spin" />;
      default:
        return <Circle className="w-4 h-4 text-gray-400" />;
    }
  };

  return (
    <ErrorBoundary>
      <div className="h-full flex flex-col">
      {/* 4-Layer Flow Bar */}
      <div className="bg-gradient-to-r from-gray-50 to-white border-b border-gray-200 px-6 py-4">
        <div className="flex items-center justify-between">
          {/* 4 Layer Flow */}
          {(['cognitive', 'planning', 'execution', 'response'] as const).map((layerType, index) => {
            const layerState = layers[layerType];
            const layerLabels = {
              cognitive: { name: 'Cognitive', desc: '의도 분석' },
              planning: { name: 'Planning', desc: '계획 수립' },
              execution: { name: 'Execution', desc: '실행' },
              response: { name: 'Response', desc: '결과 생성' }
            };
            const label = layerLabels[layerType];

            return (
              <React.Fragment key={layerType}>
                <div className="flex items-center gap-2 relative">
                  <div className={`relative p-2.5 rounded-full transition-all duration-300 ${
                    layerState.status === 'completed' ? 'bg-gradient-to-br from-green-400 to-green-600 shadow-lg shadow-green-200' :
                    layerState.status === 'running' ? 'bg-gradient-to-br from-blue-400 to-blue-600 shadow-lg shadow-blue-200' :
                    layerState.status === 'error' ? 'bg-gradient-to-br from-red-400 to-red-600 shadow-lg shadow-red-200' :
                    layerState.status === 'waiting_hitl' ? 'bg-gradient-to-br from-amber-400 to-amber-600 shadow-lg shadow-amber-200' :
                    'bg-gray-100 border border-gray-300'
                  }`}>
                    {layerState.status === 'running' && (
                      <div className="absolute inset-0 rounded-full bg-blue-400 animate-ping opacity-20" />
                    )}
                    <div className={layerState.status !== 'idle' ? 'text-white' : ''}>
                      {layerState.status === 'completed' ? (
                        <Check className="w-4 h-4" />
                      ) : layerState.status === 'running' ? (
                        <Loader2 className="w-4 h-4 animate-spin" />
                      ) : layerState.status === 'error' ? (
                        <X className="w-4 h-4" />
                      ) : layerState.status === 'waiting_hitl' ? (
                        <AlertCircle className="w-4 h-4" />
                      ) : (
                        <Circle className="w-4 h-4" />
                      )}
                    </div>
                  </div>
                  <div className="flex flex-col">
                    <span className={`text-sm font-semibold ${
                      layerState.status === 'completed' ? 'text-green-700' :
                      layerState.status === 'running' ? 'text-blue-700' :
                      layerState.status === 'error' ? 'text-red-700' :
                      layerState.status === 'waiting_hitl' ? 'text-amber-700' :
                      'text-gray-500'
                    }`}>
                      {label.name}
                    </span>
                    <span className="text-xs text-gray-500">{label.desc}</span>
                    {layerState.status === 'running' && (
                      <span className="text-xs text-blue-500">진행 중...</span>
                    )}
                  </div>
                </div>
                {index < 3 && (
                  <div className="flex-1 mx-2 relative max-w-[100px]">
                    <div className="h-0.5 bg-gray-200 rounded">
                      <div className={`h-full rounded transition-all duration-1000 ease-out ${
                        layerState.status === 'completed'
                          ? 'bg-gradient-to-r from-green-500 to-blue-500 w-full'
                          : layerState.status === 'running'
                          ? 'bg-gradient-to-r from-blue-400 to-blue-500 w-1/2'
                          : 'w-0'
                      }`} />
                    </div>
                  </div>
                )}
              </React.Fragment>
            );
          })}
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 flex overflow-hidden">
        {/* Chat Panel */}
        <div className="w-[30%] bg-gray-50 border-r border-gray-200 flex flex-col">
          <div className="px-4 py-3 bg-white border-b border-gray-200 flex items-center justify-between">
            <h3 className="font-semibold">ADALLPIN Agent</h3>
            <div className="flex items-center gap-2">
              <div className="w-2 h-2 bg-green-500 rounded-full" />
              <span className="text-xs text-green-600 font-medium">Connected</span>
            </div>
          </div>

          {/* Control Mode */}
          {controlMode && (
            <div className="bg-green-50 border-b border-green-200">
              <div
                className="px-4 py-3 bg-green-100 flex items-center justify-between cursor-pointer"
                onClick={() => dispatch(toggleControlMode())}
              >
                <div>
                  <h4 className="font-semibold text-green-800">Control Mode</h4>
                  <p className="text-xs text-green-600 mt-1">HITL 승인 대기 중</p>
                </div>
                <ChevronUp className="w-4 h-4 text-green-700" />
              </div>
              <div className="p-4 space-y-2">
                {todos.map((todo, index) => (
                  <div key={todo.id} className="flex items-center gap-2">
                    <span className="text-xs text-gray-500 w-4">{index + 1}</span>
                    {todo.status === 'done' ? (
                      <Check className="w-4 h-4 text-green-600" />
                    ) : todo.status === 'running' ? (
                      <Loader2 className="w-4 h-4 text-blue-600 animate-spin" />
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
                      <AlertCircle className="w-4 h-4 text-amber-500" />
                    )}
                  </div>
                ))}
                <div className="flex gap-2 mt-4">
                  <button className="flex-1 px-3 py-2 bg-white border border-gray-300 rounded text-sm">
                    취소
                  </button>
                  <button className="flex-1 px-3 py-2 bg-green-600 text-white rounded text-sm hover:bg-green-700">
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
                  <div key={message.id} className="bg-blue-50 border border-blue-400 rounded-xl p-3 max-w-[95%]">
                    <p className="text-xs font-semibold text-blue-600 uppercase tracking-wide mb-2">
                      🤔 이렇게 이해했어요 — 맞나요?
                    </p>
                    <p className="text-sm font-semibold mb-2">{plan.summary}</p>
                    <div className="bg-white/70 rounded-lg p-2 mb-3 space-y-1">
                      {plan.steps.map((step, i) => (
                        <p key={i} className="text-xs text-gray-600 flex gap-2">
                          <span className="text-blue-500 font-semibold flex-shrink-0">{i + 1}</span>
                          {step}
                        </p>
                      ))}
                    </div>
                    <div className="flex gap-2">
                      <button
                        onClick={() => dispatch(confirmClarify())}
                        className="px-3 py-1.5 bg-blue-600 text-white text-xs rounded-lg font-semibold hover:bg-blue-700"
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
                  <div key={message.id} className="bg-amber-50 border border-amber-400 rounded-xl p-3 max-w-[95%]">
                    <div className="flex items-center gap-2 mb-2">
                      <div className="w-2 h-2 rounded-full bg-amber-400 animate-pulse" />
                      <p className="text-xs font-semibold text-amber-700 uppercase tracking-wide">
                        잠깐 — 방향 결정이 필요해요
                      </p>
                    </div>
                    <p className="text-sm font-semibold mb-3 whitespace-pre-line">{message.gateQuestion}</p>
                    <div className="grid grid-cols-2 gap-2 mb-3">
                      {message.gateChoices.map((choice: GateChoice) => (
                        <button
                          key={choice.id}
                          onClick={() => dispatch(selectGateChoice({ choiceLabel: choice.label }))}
                          className={`p-2 rounded-lg border text-left hover:border-green-400 hover:bg-green-50 transition-colors ${
                            choice.effectType === 'good'
                              ? 'border-green-300 bg-green-50/50'
                              : 'border-gray-200 bg-white'
                          }`}
                        >
                          <p className="text-xs font-semibold mb-1">{choice.label}</p>
                          <p className="text-xs text-gray-400 mb-1">{choice.subLabel}</p>
                          <p className={`text-xs ${
                            choice.effectType === 'good' ? 'text-green-600' :
                            choice.effectType === 'warn' ? 'text-amber-600' : 'text-gray-500'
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

              // 일반 텍스트 버블 (기존 그대로)
              return (
                <div
                  key={message.id}
                  className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}
                >
                  <div className={`max-w-[80%] rounded-lg px-4 py-2 ${
                    message.role === 'user' ? 'bg-blue-600 text-white' : 'bg-white'
                  }`}>
                    <p className="text-sm whitespace-pre-line">{message.content}</p>
                    <p className={`text-xs mt-1 ${
                      message.role === 'user' ? 'text-blue-100' : 'text-gray-400'
                    }`}>
                      {message.timestamp}
                    </p>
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
                className="flex-1 px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
              <button
                onClick={() => dispatch(setInputValue(''))}
                className="p-2 text-gray-400 hover:text-gray-600"
              >
                <X className="w-5 h-5" />
              </button>
              <button
                onClick={handleSendMessage}
                className="p-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
              >
                <Send className="w-5 h-5" />
              </button>
            </div>
          </div>
        </div>

        {/* Task Panel - TODO List */}
        <div className="w-[40%] bg-white flex flex-col">
          <div className="px-6 py-4 border-b border-gray-200">
            <div className="flex items-center justify-between">
              <h3 className="font-semibold">작업 내용</h3>
              <span className="text-sm text-gray-500">
                {tasks.filter(t => t.status === 'done').length}/{tasks.length} 완료
              </span>
            </div>
          </div>

          <div className="flex-1 overflow-y-auto p-6">
            {/* 모든 Task를 순서대로 표시 (레이어 제목 없이) */}
            <div className="space-y-2">
              {tasks.map(task => (
                <div
                  key={task.id}
                  className={`flex items-start gap-3 p-3 rounded-lg transition-all ${
                    task.status === 'running' ? 'bg-blue-50 border border-blue-200' :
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
                            tag === 'API' ? 'bg-blue-100 text-blue-700' :
                            tag === '연동' ? 'bg-green-100 text-green-700' :
                            tag === '데이터' ? 'bg-indigo-100 text-indigo-700' :
                            tag === '수집' ? 'bg-purple-100 text-purple-700' :
                            tag === '분석' ? 'bg-amber-100 text-amber-700' :
                            tag === 'AI' ? 'bg-red-100 text-red-700' :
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
                <div className="mt-4 p-3 bg-amber-50 border border-amber-200 rounded-lg">
                  <div className="flex items-center gap-2">
                    <AlertCircle className="w-4 h-4 text-amber-600" />
                    <span className="text-sm font-medium text-amber-700">HITL 승인 대기 중</span>
                  </div>
                  <p className="text-xs text-amber-600 mt-1">
                    생성된 소재 3종이 HITL 센터에서 승인 대기 중입니다.
                  </p>
                  <button
                    onClick={() => window.location.href = '/hitl'}
                    className="mt-2 px-3 py-1 bg-amber-600 text-white text-xs rounded-lg hover:bg-amber-700"
                  >
                    HITL 센터로 이동 →
                  </button>
                </div>
              )}
            </div>
          </div>

          {/* System Logs */}
          <div className="border-t border-gray-200">
            <div
              className="px-6 py-3 flex items-center justify-between cursor-pointer hover:bg-gray-50"
              onClick={() => setShowLogs(!showLogs)}
            >
              <div className="flex items-center gap-2">
                <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse" />
                <span className="text-sm font-medium">System Logs</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-xs text-gray-500">tail -f system.log</span>
                {showLogs ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
              </div>
            </div>
            {showLogs && (
              <div className="px-6 pb-4 max-h-48 overflow-y-auto">
                <div className="bg-gray-900 text-green-400 p-3 rounded text-xs font-mono space-y-1">
                  {logs.map((log, index) => (
                    <div key={index} className={
                      log.type === 'error' ? 'text-red-400' :
                      log.type === 'warn' ? 'text-amber-400' :
                      log.type === 'success' ? 'text-blue-400' : ''
                    }>
                      [{log.time}] {log.message}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Layer Preview Panel */}
        <div className="w-[30%] bg-gray-50 flex flex-col">
          <div className="px-6 py-4 bg-white border-b border-gray-200">
            <div className="flex items-center justify-between">
              <h3 className="font-semibold">단계별 결과 미리보기</h3>
              <div className="flex items-center gap-2">
                {wsConnected ? (
                  <div className="flex items-center gap-1 text-xs text-green-600">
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
    </div>
    </ErrorBoundary>
  );
};