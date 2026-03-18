import { configureStore } from '@reduxjs/toolkit';
import campaignReducer from '../features/campaign/campaignSlice';
import channelReducer from '../features/channel/channelSlice';
import creativeReducer from '../features/creative/creativeSlice';
import hitlReducer from '../features/hitl/hitlSlice';
import portfolioReducer from '../features/portfolio/portfolioSlice';
import agentChatReducer from '../features/agentChat/agentChatSlice';

export const store = configureStore({
  reducer: {
    campaign: campaignReducer,
    channel: channelReducer,
    creative: creativeReducer,
    hitl: hitlReducer,
    portfolio: portfolioReducer,
    agentChat: agentChatReducer,
  },
});

export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;