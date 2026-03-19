import {
  KpiSummary,
  ChannelPerformance,
  AiInsight,
  Creative,
  HitlItem,
  Client,
  TeamMember,
  PipelineStep,
  TodoItem,
  ChatMessage,
  TaskItem,
  SystemLog,
  BudgetSimulation
} from '../types';

export const MOCK_CLIENT_LIST = ['클라이언트 A', '클라이언트 B', '클라이언트 C', '클라이언트 D', '클라이언트 E'];

export const MOCK_KPI: KpiSummary = {
  roas: 385,
  roasChange: 12,
  spend: 2140000,
  spendBudget: 3000000,
  conversions: 247,
  cpa: 8664,
  monthlyAchievement: 63,
  monthlyPrediction: 104,
  // 추가
  mer: 4.2,
  merChange: 0.3,
  campaignDays: 5,
  campaignStage: 'learning',
};

export const MOCK_CHANNELS: ChannelPerformance[] = [
  { channel: 'naver', status: 'safe', spend: 780000, roas: 421, ctr: 3.2, cpa: 7100, budgetRate: 78, cvr: 3.2, visitRetention: 41, purchaseRetention: 22 },
  { channel: 'kakao', status: 'warning', spend: 510000, roas: 298, ctr: 2.1, cpa: 11400, budgetRate: 85, cvr: 1.9, visitRetention: 33, purchaseRetention: 14 },
  { channel: 'meta', status: 'danger', spend: 610000, roas: 201, ctr: 1.4, cpa: 18200, budgetRate: 61, cvr: 1.1, visitRetention: 27, purchaseRetention: 9 },
  { channel: 'google', status: 'safe', spend: 240000, roas: 510, ctr: 5.1, cpa: 5800, budgetRate: 42, cvr: 4.1, visitRetention: 48, purchaseRetention: 28 },
];

export const MOCK_AI_INSIGHTS: AiInsight[] = [
  { type: 'danger', title: '메타 CTR 급락', description: '소재 #M-04 Freq 4.7, CTR 1.4% (기준 2.5% 이탈). 소재 교체 권고' },
  { type: 'warning', title: '카카오 예산 85% 소진', description: '오후 3시 기준. 야간 노출 누락 위험. 예산 증액 제안 대기' },
  { type: 'info', title: '구글 ROAS 510%', description: '스킨케어_25-34 그룹 고성과. 예산 +15만 시 전환 +18% 예상' },
];

export const MOCK_CREATIVES: Creative[] = [
  {
    id: 'N-02', name: '#N-02 봄캠페인A', channel: 'naver', spec: '250×250', ctr: 4.8, cvr: 3.2, roas: 421, cpa: 7100, frequency: 1.4, days: 7, status: 'winner',
    aiScore: { sales: 88, short: 92, clear: 85, visual: 90, benefit: 87 },
    aiScoreFeedback: '전반적으로 우수. 베네핏 문구를 첫 줄로 이동 권장',
    lifeExpectDays: 8,
  },
  {
    id: 'G-01', name: '#G-01 스킨25-34', channel: 'google', spec: '반응형', ctr: 5.1, cvr: 4.1, roas: 510, cpa: 5800, frequency: 1.1, days: 7, status: 'winner',
    aiScore: { sales: 91, short: 95, clear: 90, visual: 93, benefit: 92 },
    aiScoreFeedback: '5개 조건 모두 기준 이상. 현행 유지',
    lifeExpectDays: 12,
  },
  {
    id: 'K-03', name: '#K-03 카카오B', channel: 'kakao', spec: '1200×628', ctr: 2.9, cvr: 2.4, roas: 298, cpa: 9200, frequency: 2.2, days: 10, status: 'monitoring',
    aiScore: { sales: 72, short: 80, clear: 68, visual: 75, benefit: 70 },
    aiScoreFeedback: '명확함 점수 낮음. CTA 문구 단순화 필요',
    lifeExpectDays: 4,
  },
  {
    id: 'M-04', name: '#M-04 토너기획전', channel: 'meta', spec: '1080×1080', ctr: 1.4, cvr: 1.1, roas: 201, cpa: 18200, frequency: 4.7, days: 14, status: 'replace',
    aiScore: { sales: 55, short: 60, clear: 50, visual: 62, benefit: 48 },
    aiScoreFeedback: '고객 중심 메시지 부재. 전면 재기획 권고',
    lifeExpectDays: 0,
  },
  {
    id: 'N-03', name: '#N-03 리타겟팅', channel: 'naver', spec: '728×90', ctr: 3.1, cvr: 2.8, roas: 356, cpa: 8900, frequency: 1.8, days: 5, status: 'normal',
    aiScore: { sales: 75, short: 78, clear: 72, visual: 80, benefit: 74 },
    aiScoreFeedback: '평균 수준. 시각적 요소 강화 권장',
    lifeExpectDays: 6,
  },
  {
    id: 'K-04', name: '#K-04 신제품런칭', channel: 'kakao', spec: '800×600', ctr: 2.5, cvr: 2.1, roas: 276, cpa: 12300, frequency: 3.1, days: 12, status: 'monitoring',
    aiScore: { sales: 65, short: 70, clear: 63, visual: 68, benefit: 66 },
    aiScoreFeedback: '전체적으로 개선 필요. 핵심 메시지 재정립 권고',
    lifeExpectDays: 3,
  },
  {
    id: 'M-05', name: '#M-05 브랜드인지', channel: 'meta', spec: '1200×628', ctr: 1.8, cvr: 1.5, roas: 234, cpa: 15600, frequency: 3.9, days: 9, status: 'normal',
    aiScore: { sales: 60, short: 65, clear: 58, visual: 64, benefit: 62 },
    aiScoreFeedback: '성과 저조. 타겟 재설정과 메시지 변경 필요',
    lifeExpectDays: 2,
  },
  {
    id: 'G-02', name: '#G-02 검색광고A', channel: 'google', spec: '텍스트', ctr: 4.2, cvr: 3.8, roas: 468, cpa: 6200, frequency: 1.2, days: 8, status: 'winner',
    aiScore: { sales: 85, short: 88, clear: 87, visual: 82, benefit: 86 },
    aiScoreFeedback: '우수한 성과. 키워드 확장 고려',
    lifeExpectDays: 10,
  },
];

export const MOCK_HITL_ITEMS: HitlItem[] = [
  {
    id: 'h1',
    type: 'creative',
    title: '메타 교체 소재 3종 생성 완료',
    description: '승인하면 즉시 메타에 업로드됩니다',
    clientName: '현재 클라이언트',
    createdAt: '10:34 AM',
    waitMinutes: 312,
    status: 'pending',
    urgency: 'critical',
    consequence: '매분 ₩2,100 소진 중 — 지금 교체하면 오늘 ₩25K 절약',
  },
  {
    id: 'h2',
    type: 'budget',
    title: '구글 예산 증액 — 방향 선택 필요',
    description: 'AI가 두 가지 옵션을 제안했어요',
    clientName: '현재 클라이언트',
    createdAt: '09:47 AM',
    waitMinutes: 64,
    status: 'pending',
    urgency: 'warning',
    consequence: '선택 안 하면 구글 고성과 기회 손실',
    choices: [
      {
        id: 'ch1',
        label: '구글 예산 증액',
        description: '메타 -₩150K → 구글 +₩150K',
        effect: '예상 ROAS: 385% → 416% · 전환 +18건/일',
        effectType: 'positive',
        isRecommended: true,
      },
      {
        id: 'ch2',
        label: '현행 유지',
        description: '현재 배분 유지',
        effect: '메타 소재 교체 후 재평가',
        effectType: 'warning',
        isRecommended: false,
      },
    ],
  },
  {
    id: 'h3',
    type: 'report',
    title: '주간 성과 보고서 — 클라이언트 발송 대기',
    description: 'PDF + PPT 자동 생성 완료',
    clientName: '현재 클라이언트',
    createdAt: '10:51 AM',
    waitMinutes: 23,
    status: 'pending',
    urgency: 'normal',
    consequence: '클라이언트 약속 발송 시각 오후 5시',
  },
  {
    id: 'h4',
    type: 'campaign',
    title: '카카오 배너 2종 — 교체 소재 생성',
    description: '#K-03 피로도 감지 → 신규 소재 제안',
    clientName: '현재 클라이언트',
    createdAt: '09:00 AM',
    waitMinutes: 108,
    status: 'pending',
    urgency: 'warning',
    consequence: '카카오 CTR 지속 하락 중',
  },
];

export const MOCK_CLIENTS: Client[] = [
  { id: 'c1', name: '클라이언트 A', ae: '김지수', roas: 385, roasVsTarget: 10, riskLevel: 'safe', riskScore: 1, contractExpiry: '26.06.30', revenue: 3360000, mer: 4.2, ltv: 115000, ltvChange: 11 },
  { id: 'c2', name: '클라이언트 B', ae: '이서연', roas: 201, roasVsTarget: -29, riskLevel: 'danger', riskScore: 3, contractExpiry: '26.04.03', revenue: 2240000, mer: 2.1, ltv: 42000, ltvChange: -8 },
  { id: 'c3', name: '클라이언트 C', ae: '김지수', roas: 298, roasVsTarget: -14, riskLevel: 'warning', riskScore: 2, contractExpiry: '26.08.15', revenue: 1520000, mer: 3.4, ltv: 68000, ltvChange: -3 },
  { id: 'c4', name: '클라이언트 D', ae: '박민호', roas: 422, roasVsTarget: 22, riskLevel: 'safe', riskScore: 1, contractExpiry: '26.09.30', revenue: 2480000, mer: 5.1, ltv: 134000, ltvChange: 18 },
  { id: 'c5', name: '클라이언트 E', ae: '박민호', roas: 347, roasVsTarget: 4, riskLevel: 'safe', riskScore: 1, contractExpiry: '26.12.31', revenue: 1920000, mer: 3.9, ltv: 89000, ltvChange: 4 },
  { id: 'c6', name: '클라이언트 F', ae: '최준혁', roas: 256, roasVsTarget: -18, riskLevel: 'warning', riskScore: 2, contractExpiry: '26.05.15', revenue: 1840000, mer: 2.8, ltv: 56000, ltvChange: -5 },
  { id: 'c7', name: '클라이언트 G', ae: '이서연', roas: 412, roasVsTarget: 15, riskLevel: 'safe', riskScore: 1, contractExpiry: '26.11.30', revenue: 2120000, mer: 4.8, ltv: 128000, ltvChange: 15 },
  { id: 'c8', name: '클라이언트 H', ae: '김지수', roas: 178, roasVsTarget: -42, riskLevel: 'danger', riskScore: 4, contractExpiry: '26.03.31', revenue: 980000, mer: 1.9, ltv: 38000, ltvChange: -12 },
  { id: 'c9', name: '클라이언트 I', ae: '박민호', roas: 364, roasVsTarget: 8, riskLevel: 'safe', riskScore: 1, contractExpiry: '26.10.31', revenue: 1760000, mer: 4.0, ltv: 92000, ltvChange: 6 },
  { id: 'c10', name: '클라이언트 J', ae: '최준혁', roas: 289, roasVsTarget: -11, riskLevel: 'warning', riskScore: 2, contractExpiry: '26.07.31', revenue: 2560000, mer: 3.1, ltv: 72000, ltvChange: -2 },
];

export const MOCK_TEAM_MEMBERS: TeamMember[] = [
  { id: 'm1', name: '김지수', initials: '김지', clientCount: 4, clients: ['클라이언트 A', '클라이언트 C', '클라이언트 H'], operatingBudget: 61000000, kpiAchieved: 3, kpiTotal: 4, savedHours: 38, hitlDelayed: 1 },
  { id: 'm2', name: '박민호', initials: '박민', clientCount: 3, clients: ['클라이언트 D', '클라이언트 E', '클라이언트 I'], operatingBudget: 55000000, kpiAchieved: 3, kpiTotal: 3, savedHours: 31, hitlDelayed: 0 },
  { id: 'm3', name: '이서연', initials: '이서', clientCount: 3, clients: ['클라이언트 B', '클라이언트 G'], operatingBudget: 48000000, kpiAchieved: 2, kpiTotal: 3, savedHours: 27, hitlDelayed: 2 },
  { id: 'm4', name: '최준혁', initials: '최준', clientCount: 2, clients: ['클라이언트 F', '클라이언트 J'], operatingBudget: 54000000, kpiAchieved: 2, kpiTotal: 2, savedHours: 38, hitlDelayed: 0 },
];

// Agent Chat mock data
export const MOCK_PIPELINE_STEPS: PipelineStep[] = [
  { id: 'cognitive', label: 'Cognitive', status: 'done' },
  { id: 'planning', label: 'Planning', status: 'done' },
  { id: 'execution', label: 'Execution', status: 'running' },
  { id: 'response', label: 'Response', status: 'pending' },
];

export const MOCK_TODOS: TodoItem[] = [];

export const MOCK_CHAT_MESSAGES: ChatMessage[] = [
  {
    id: 'msg-welcome',
    role: 'assistant',
    cardType: 'text',
    content: '안녕하세요! ADALLPIN Agent입니다.\n무엇을 도와드릴까요?',
    timestamp: new Date().toLocaleTimeString('ko-KR', { hour: '2-digit', minute: '2-digit' }),
  },
];

export const MOCK_TASKS: TaskItem[] = [];

export const MOCK_SYSTEM_LOGS: SystemLog[] = [
  { time: '10:29:12', message: 'Agent 초기화 완료', type: 'success' },
  { time: '10:29:13', message: 'WebSocket 연결 성공', type: 'info' },
  { time: '10:29:14', message: '데이터 수집 시작', type: 'info' },
];

// Chart mock data for ChannelAnalysis
export const MOCK_CHART_DATA = [
  { date: '3/11', roas: 380, ctr: 3.1, cpa: 8900 },
  { date: '3/12', roas: 395, ctr: 3.3, cpa: 8600 },
  { date: '3/13', roas: 375, ctr: 3.0, cpa: 9100 },
  { date: '3/14', roas: 410, ctr: 3.5, cpa: 8200 },
  { date: '3/15', roas: 385, ctr: 3.2, cpa: 8664 },
  { date: '3/16', roas: 420, ctr: 3.6, cpa: 8100 },
  { date: '3/17', roas: 385, ctr: 3.2, cpa: 8664 },
];

// Funnel data for ChannelAnalysis
export const MOCK_FUNNEL_DATA = [
  { stage: '노출', value: 524000, dropoff: 0 },
  { stage: '클릭', value: 16768, dropoff: 96.8 },
  { stage: '랜딩', value: 13414, dropoff: 20.0 },
  { stage: '장바구니', value: 2683, dropoff: 80.0 },
  { stage: '구매', value: 247, dropoff: 90.8 },
];

// 신규 추가 - Budget Simulation
export const MOCK_BUDGET_SIMULATION: BudgetSimulation = {
  allocations: [
    { channel: 'google', currentPct: 30, simulatedPct: 35 },
    { channel: 'meta', currentPct: 28, simulatedPct: 32 },
    { channel: 'naver', currentPct: 24, simulatedPct: 20 },
    { channel: 'kakao', currentPct: 18, simulatedPct: 13 },
  ],
  predicted: {
    roas: 4.5,
    roasDelta: 0.3,
    conversions: 920,
    conversionsDelta: 73,
    cpa: 12100,
    cpaDelta: -1100,
  },
};