export type CampaignStatus = 'running' | 'paused' | 'ended';
export type RiskLevel = 'danger' | 'warning' | 'safe';
export type HitlType = 'creative' | 'budget' | 'report' | 'campaign';
export type HitlStatus = 'pending' | 'delayed' | 'approved' | 'rejected';
export type ChannelType = 'naver' | 'kakao' | 'meta' | 'google';

export interface KpiSummary {
  roas: number;
  roasChange: number;
  spend: number;
  spendBudget: number;
  conversions: number;
  cpa: number;
  monthlyAchievement: number;
  monthlyPrediction: number;
  // 추가
  mer: number;
  merChange: number;
  campaignDays: number;
  campaignStage: 'learning' | 'mature' | 'optimizing';
}

export interface ChannelPerformance {
  channel: ChannelType;
  status: 'safe' | 'warning' | 'danger';
  spend: number;
  roas: number;
  ctr: number;
  cpa: number;
  budgetRate: number;
  // 추가
  cvr: number;
  visitRetention: number;
  purchaseRetention: number;
}

export interface AiInsight {
  type: 'danger' | 'warning' | 'info';
  title: string;
  description: string;
}

export interface Creative {
  id: string;
  name: string;
  channel: ChannelType;
  spec: string;
  ctr: number;
  cvr: number;
  roas: number;
  cpa: number;
  frequency: number;
  days: number;
  status: 'winner' | 'monitoring' | 'replace' | 'normal';
  // 추가
  aiScore: {
    sales: number;
    short: number;
    clear: number;
    visual: number;
    benefit: number;
  };
  aiScoreFeedback: string;
  lifeExpectDays: number;
}

export type HitlUrgency = 'critical' | 'warning' | 'normal';

export interface HitlItem {
  id: string;
  type: HitlType;
  title: string;
  description: string;
  clientName: string;
  createdAt: string;
  waitMinutes: number;
  status: HitlStatus;
  urgency: HitlUrgency;           // 추가
  consequence?: string;           // 추가 — 방치 시 결과 메시지
  choices?: HitlBudgetChoice[];   // 추가 — budget_choice 타입용
}

export interface Client {
  id: string;
  name: string;
  ae: string;
  roas: number;
  roasVsTarget: number;
  riskLevel: RiskLevel;
  riskScore: number; // 1~5
  contractExpiry: string;
  revenue: number;
  // 추가
  mer: number;
  ltv: number;
  ltvChange: number;
}

export interface TeamMember {
  id: string;
  name: string;
  initials: string;
  clientCount: number;
  clients: string[];
  operatingBudget: number;
  kpiAchieved: number;
  kpiTotal: number;
  savedHours: number;
  hitlDelayed: number;
}

// 신규 타입 - BudgetSimulation
export interface BudgetSimulation {
  allocations: {
    channel: ChannelType;
    currentPct: number;
    simulatedPct: number;
  }[];
  predicted: {
    roas: number;
    roasDelta: number;
    conversions: number;
    conversionsDelta: number;
    cpa: number;
    cpaDelta: number;
  };
}

// Agent Chat types
export type PipelineStepStatus = 'pending' | 'running' | 'done' | 'error';

export interface PipelineStep {
  id: string;
  label: string;
  status: PipelineStepStatus;
}

export interface TodoItem {
  id: string;
  label: string;
  status: 'pending' | 'running' | 'done';
  tags: string[];
  requiresHitl: boolean;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  cardType: 'text' | 'clarify' | 'gate'; // 추가
  content?: string;                        // string → string? 로 변경
  timestamp: string;
  // clarify 카드용
  clarifyPlan?: {
    clientName: string;
    summary: string;
    steps: string[];
  };
  // gate 카드용
  gateQuestion?: string;
  gateChoices?: GateChoice[];
}

export interface TaskItem {
  id: string;
  index: number;
  label: string;
  tags: string[];
  status: 'pending' | 'running' | 'done';
  layer: LayerType;  // 어떤 layer에서 실행되는지
  result?: string;   // 실행 결과
}

export interface SystemLog {
  time: string;
  message: string;
  type: 'info' | 'success' | 'warn' | 'error';
}

// 새 타입 추가
export interface GateChoice {
  id: string;
  label: string;
  subLabel: string;
  effect: string;
  effectType: 'good' | 'warn' | 'neutral';
}

export interface HitlBudgetChoice {
  id: string;
  label: string;
  description: string;
  effect: string;
  effectType: 'positive' | 'warning' | 'neutral';
  isRecommended: boolean;
}

// LangGraph Layer 타입 정의
export type LayerType = 'cognitive' | 'planning' | 'execution' | 'response';
export type LayerStatus = 'idle' | 'running' | 'completed' | 'error' | 'waiting_hitl';
export type ExecutionType = 'sequential' | 'parallel' | 'swarm';

export interface CognitiveOutput {
  originalInput: string;
  correctedInput: string | null;
  intentAnalysis: {
    action: string;
    target: string;
    client: string;
    channel?: string;
  };
  confidence: number;
}

export interface PlanningOutput {
  selectedAgents: string[];
  executionPlan: {
    type: ExecutionType;
    steps: string[];
  };
  estimatedTime: string;
  hitlRequired: string[];
}

export interface ExecutionStep {
  name: string;
  result: any;
  status: 'pending' | 'running' | 'completed' | 'error';
}

export interface ExecutionOutput {
  currentStep: number;
  totalSteps: number;
  steps: Record<string, ExecutionStep>;
}

export interface ResponseOutput {
  outputType: 'text' | 'image' | 'graph' | 'ppt' | 'mov';
  format: string;
  preview: any;
  data: any;
}

export interface LayerState<T> {
  status: LayerStatus;
  output: T | null;
  error: string | null;
  timestamp?: string;
}

export interface EngineMessage {
  layer: LayerType;
  type: 'progress' | 'hitl' | 'result' | 'log' | 'error';
  data: {
    status?: LayerStatus;
    output?: any;
    todo?: TodoItem[];
    hitlRequest?: any;
    error?: string;
    log?: string;
  };
}