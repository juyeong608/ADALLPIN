import { createSlice, PayloadAction } from '@reduxjs/toolkit';
import { KpiSummary, ChannelPerformance, AiInsight } from '../../types';
import { MOCK_KPI, MOCK_CHANNELS, MOCK_AI_INSIGHTS, MOCK_CLIENT_LIST } from '../../constants/mock';

interface CampaignState {
  selectedClient: string;
  kpiSummary: KpiSummary;
  channels: ChannelPerformance[];
  aiInsights: AiInsight[];
  clientList: string[];
}

const initialState: CampaignState = {
  selectedClient: MOCK_CLIENT_LIST[0],
  kpiSummary: MOCK_KPI,
  channels: MOCK_CHANNELS,
  aiInsights: MOCK_AI_INSIGHTS,
  clientList: MOCK_CLIENT_LIST,
};

const campaignSlice = createSlice({
  name: 'campaign',
  initialState,
  reducers: {
    setSelectedClient: (state, action: PayloadAction<string>) => {
      state.selectedClient = action.payload;
    },
    updateKpiSummary: (state, action: PayloadAction<Partial<KpiSummary>>) => {
      state.kpiSummary = { ...state.kpiSummary, ...action.payload };
    },
    updateChannelStatus: (state, action: PayloadAction<{ channel: string; status: 'safe' | 'warning' | 'danger' }>) => {
      const channel = state.channels.find(c => c.channel === action.payload.channel);
      if (channel) {
        channel.status = action.payload.status;
      }
    },
    addAiInsight: (state, action: PayloadAction<AiInsight>) => {
      state.aiInsights.unshift(action.payload);
    },
  },
});

export const { setSelectedClient, updateKpiSummary, updateChannelStatus, addAiInsight } = campaignSlice.actions;
export default campaignSlice.reducer;