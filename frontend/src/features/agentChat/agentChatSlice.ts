import { createSlice, PayloadAction } from '@reduxjs/toolkit';
import {
  PipelineStep,
  TodoItem,
  ChatMessage,
  TaskItem,
  SystemLog,
  LayerState,
  CognitiveOutput,
  PlanningOutput,
  ExecutionOutput,
  ResponseOutput,
  EngineMessage,
  LayerType,
  LayerStatus
} from '../../types';
import {
  MOCK_PIPELINE_STEPS,
  MOCK_TODOS,
  MOCK_CHAT_MESSAGES,
  MOCK_TASKS,
  MOCK_SYSTEM_LOGS
} from '../../constants/mock';

interface AgentChatState {
  pipelineSteps: PipelineStep[];
  messages: ChatMessage[];
  todos: TodoItem[];
  tasks: TaskItem[];
  logs: SystemLog[];
  previewContent: string | null;
  isRunning: boolean;
  controlMode: boolean;
  hitlPending: TodoItem | null;
  inputValue: string;
  // 4-layer 상태 추가
  layers: {
    cognitive: LayerState<CognitiveOutput>;
    planning: LayerState<PlanningOutput>;
    execution: LayerState<ExecutionOutput>;
    response: LayerState<ResponseOutput>;
  };
  wsConnected: boolean;
  currentLayer: LayerType | null;
}

const initialState: AgentChatState = {
  pipelineSteps: MOCK_PIPELINE_STEPS,
  messages: MOCK_CHAT_MESSAGES,
  todos: MOCK_TODOS,
  tasks: MOCK_TASKS,
  logs: MOCK_SYSTEM_LOGS,
  previewContent: null,
  isRunning: false,
  controlMode: false,
  hitlPending: null,
  inputValue: '',
  layers: {
    cognitive: { status: 'idle', output: null, error: null },
    planning: { status: 'idle', output: null, error: null },
    execution: { status: 'idle', output: null, error: null },
    response: { status: 'idle', output: null, error: null },
  },
  wsConnected: false,
  currentLayer: null,
};

const agentChatSlice = createSlice({
  name: 'agentChat',
  initialState,
  reducers: {
    sendMessage: (state, action: PayloadAction<string>) => {
      const newMessage: ChatMessage = {
        id: `msg-${Date.now()}`,
        role: 'user',
        cardType: 'text',
        content: action.payload,
        timestamp: new Date().toLocaleTimeString('ko-KR', { hour: '2-digit', minute: '2-digit' }),
      };
      state.messages.push(newMessage);
      state.inputValue = '';
      state.isRunning = true;

      // Generate dynamic tasks based on the message
      const message = action.payload.toLowerCase();
      let newTasks: TaskItem[] = [];

      if (message.includes('성과') && message.includes('분석')) {
        newTasks = [
          { id: 't1', index: 1, label: '전체 캠페인 데이터 수집', tags: ['API', '데이터'], status: 'pending' as const, layer: 'cognitive' as const },
          { id: 't2', index: 2, label: 'ROAS/CPA/CTR 추이 분석', tags: ['분석'], status: 'pending' as const, layer: 'cognitive' as const },
          { id: 't3', index: 3, label: '매체별 성과 비교', tags: ['분석'], status: 'pending' as const, layer: 'planning' as const },
          { id: 't4', index: 4, label: '저성과 구간 식별', tags: ['진단'], status: 'pending' as const, layer: 'planning' as const },
          { id: 't5', index: 5, label: 'AI 개선 제안 생성', tags: ['AI', '가이드'], status: 'pending' as const, layer: 'execution' as const },
          { id: 't6', index: 6, label: '리포트 작성', tags: ['생성'], status: 'pending' as const, layer: 'response' as const },
        ];
      } else if (message.includes('소재') && (message.includes('만들') || message.includes('생성'))) {
        newTasks = [
          { id: 't1', index: 1, label: '기존 소재 성과 분석', tags: ['분석', '데이터'], status: 'pending' as const, layer: 'cognitive' as const },
          { id: 't2', index: 2, label: '타겟 오디언스 특성 파악', tags: ['타겟팅'], status: 'pending' as const, layer: 'cognitive' as const },
          { id: 't3', index: 3, label: '트렌드 키워드 수집', tags: ['트렌드', '수집'], status: 'pending' as const, layer: 'planning' as const },
          { id: 't4', index: 4, label: 'AI 카피 생성 (3종)', tags: ['AI', '생성'], status: 'pending' as const, layer: 'execution' as const },
          { id: 't5', index: 5, label: '이미지 템플릿 매칭', tags: ['생성'], status: 'pending' as const, layer: 'execution' as const },
          { id: 't6', index: 6, label: 'A/B 테스트 세팅', tags: ['검증'], status: 'pending' as const, layer: 'execution' as const },
          { id: 't7', index: 7, label: 'HITL 승인 요청', tags: ['승인'], status: 'pending' as const, layer: 'response' as const },
        ];
      } else if (message.includes('예산') && (message.includes('재배분') || message.includes('추천'))) {
        newTasks = [
          { id: 't1', index: 1, label: '현재 예산 배분 현황 확인', tags: ['데이터'], status: 'pending' as const, layer: 'cognitive' as const },
          { id: 't2', index: 2, label: '매체별 효율성 분석', tags: ['분석'], status: 'pending' as const, layer: 'cognitive' as const },
          { id: 't3', index: 3, label: '시뮬레이션 실행', tags: ['AI', '분석'], status: 'pending' as const, layer: 'planning' as const },
          { id: 't4', index: 4, label: '최적 배분안 도출', tags: ['AI', '가이드'], status: 'pending' as const, layer: 'planning' as const },
          { id: 't5', index: 5, label: '예상 효과 계산', tags: ['분석'], status: 'pending' as const, layer: 'execution' as const },
          { id: 't6', index: 6, label: 'HITL 승인 요청', tags: ['승인'], status: 'pending' as const, layer: 'response' as const },
        ];
      } else if (message.includes('타겟') && message.includes('분석')) {
        newTasks = [
          { id: 't1', index: 1, label: '현재 타겟팅 설정 확인', tags: ['데이터'], status: 'pending' as const, layer: 'cognitive' as const },
          { id: 't2', index: 2, label: '오디언스별 성과 데이터 수집', tags: ['API', '수집'], status: 'pending' as const, layer: 'cognitive' as const },
          { id: 't3', index: 3, label: '페르소나별 CTR/CVR 분석', tags: ['분석'], status: 'pending' as const, layer: 'planning' as const },
          { id: 't4', index: 4, label: '관심사/행동 패턴 분석', tags: ['AI', '분석'], status: 'pending' as const, layer: 'planning' as const },
          { id: 't5', index: 5, label: '신규 타겟 세그먼트 제안', tags: ['AI', '타겟팅'], status: 'pending' as const, layer: 'execution' as const },
          { id: 't6', index: 6, label: '타겟별 메시지 매칭', tags: ['가이드'], status: 'pending' as const, layer: 'response' as const },
        ];
      } else {
        // Default tasks for other messages
        newTasks = [
          { id: 't1', index: 1, label: '요청 사항 분석', tags: ['분석'], status: 'pending' as const, layer: 'cognitive' as const },
          { id: 't2', index: 2, label: '관련 데이터 수집', tags: ['데이터', '수집'], status: 'pending' as const, layer: 'planning' as const },
          { id: 't3', index: 3, label: 'AI 처리 실행', tags: ['AI'], status: 'pending' as const, layer: 'execution' as const },
          { id: 't4', index: 4, label: '결과 생성', tags: ['생성'], status: 'pending' as const, layer: 'response' as const },
        ];
      }

      state.tasks = newTasks;

      // Reset layers for new task
      state.layers = {
        cognitive: { status: 'idle', output: null, error: null },
        planning: { status: 'idle', output: null, error: null },
        execution: { status: 'idle', output: null, error: null },
        response: { status: 'idle', output: null, error: null },
      };
    },
    addAiResponse: (state, action: PayloadAction<ChatMessage>) => {
      state.messages.push(action.payload);
      state.isRunning = false;
    },
    confirmClarify: (state) => {
      // "맞아, 시작해" 클릭 시 — 에이전트 실행 시작
      state.isRunning = true;
      const msg: ChatMessage = {
        id: `msg-${Date.now()}`,
        role: 'user',
        cardType: 'text',
        content: '맞아, 시작해',
        timestamp: new Date().toLocaleTimeString('ko-KR', { hour: '2-digit', minute: '2-digit' }),
      };
      state.messages.push(msg);
    },
    selectGateChoice: (state, action: PayloadAction<{ choiceLabel: string }>) => {
      const msg: ChatMessage = {
        id: `msg-${Date.now()}`,
        role: 'user',
        cardType: 'text',
        content: `${action.payload.choiceLabel}(으)로 진행해줘`,
        timestamp: new Date().toLocaleTimeString('ko-KR', { hour: '2-digit', minute: '2-digit' }),
      };
      state.messages.push(msg);
    },
    updatePipelineStep: (state, action: PayloadAction<{ id: string; status: PipelineStep['status'] }>) => {
      const step = state.pipelineSteps.find(s => s.id === action.payload.id);
      if (step) {
        step.status = action.payload.status;
      }
    },
    toggleControlMode: (state) => {
      state.controlMode = !state.controlMode;
    },
    updateTodoItem: (state, action: PayloadAction<{ id: string; updates: Partial<TodoItem> }>) => {
      const todo = state.todos.find(t => t.id === action.payload.id);
      if (todo) {
        Object.assign(todo, action.payload.updates);
      }
    },
    approveTodo: (state) => {
      if (state.hitlPending) {
        state.hitlPending = null;
        state.controlMode = false;
      }
    },
    addLog: (state, action: PayloadAction<SystemLog>) => {
      state.logs.push(action.payload);
    },
    setPreviewContent: (state, action: PayloadAction<string | null>) => {
      state.previewContent = action.payload;
    },
    updateTaskStatus: (state, action: PayloadAction<{ id: string; status: TaskItem['status'] }>) => {
      const task = state.tasks.find(t => t.id === action.payload.id);
      if (task) {
        task.status = action.payload.status;
      }
    },
    setInputValue: (state, action: PayloadAction<string>) => {
      state.inputValue = action.payload;
    },
    // Layer 관련 액션 추가
    updateLayerStatus: (state, action: PayloadAction<{ layer: LayerType; status: LayerStatus }>) => {
      const { layer, status } = action.payload;
      state.layers[layer].status = status;
      state.layers[layer].timestamp = new Date().toISOString();

      if (status === 'running') {
        state.currentLayer = layer;
      } else if (status === 'completed' || status === 'error') {
        // currentLayer가 현재 layer와 같으면 null로 재설정
        if (state.currentLayer === layer) {
          state.currentLayer = null;
        }
      }
    },
    updateLayerOutput: (state, action: PayloadAction<{ layer: LayerType; output: any }>) => {
      const { layer, output } = action.payload;
      state.layers[layer].output = output;
    },
    updateLayerError: (state, action: PayloadAction<{ layer: LayerType; error: string }>) => {
      const { layer, error } = action.payload;
      state.layers[layer].status = 'error';
      state.layers[layer].error = error;
    },
    processEngineMessage: (state, action: PayloadAction<EngineMessage>) => {
      const message = action.payload;

      if (message.data.status) {
        state.layers[message.layer].status = message.data.status;
      }

      if (message.data.output) {
        state.layers[message.layer].output = message.data.output;
      }

      if (message.data.todo) {
        state.todos = message.data.todo;
      }

      if (message.data.log) {
        state.logs.push({
          time: new Date().toLocaleTimeString('ko-KR', { hour: '2-digit', minute: '2-digit', second: '2-digit' }),
          message: message.data.log,
          type: message.type === 'error' ? 'error' : 'info',
        });
      }

      if (message.type === 'hitl') {
        state.controlMode = true;
        state.hitlPending = message.data.hitlRequest;
      }
    },
    setWsConnected: (state, action: PayloadAction<boolean>) => {
      state.wsConnected = action.payload;
    },
    resetLayers: (state) => {
      state.layers = {
        cognitive: { status: 'idle', output: null, error: null },
        planning: { status: 'idle', output: null, error: null },
        execution: { status: 'idle', output: null, error: null },
        response: { status: 'idle', output: null, error: null },
      };
      state.currentLayer = null;
    },
  },
});

export const {
  sendMessage,
  addAiResponse,
  confirmClarify,
  selectGateChoice,
  updatePipelineStep,
  toggleControlMode,
  updateTodoItem,
  approveTodo,
  addLog,
  setPreviewContent,
  updateTaskStatus,
  setInputValue,
  updateLayerStatus,
  updateLayerOutput,
  updateLayerError,
  processEngineMessage,
  setWsConnected,
  resetLayers,
} = agentChatSlice.actions;

export default agentChatSlice.reducer;