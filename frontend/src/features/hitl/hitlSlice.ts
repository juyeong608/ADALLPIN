import { createSlice, PayloadAction } from '@reduxjs/toolkit';
import { HitlItem, HitlStatus } from '../../types';
import { MOCK_HITL_ITEMS } from '../../constants/mock';

interface HitlState {
  items: HitlItem[];
  selectedId: string | null;
  activeTab: 'all' | 'creative' | 'budget' | 'report' | 'campaign' | 'history';
}

const initialState: HitlState = {
  items: MOCK_HITL_ITEMS,
  selectedId: MOCK_HITL_ITEMS[0]?.id || null,
  activeTab: 'all',
};

const hitlSlice = createSlice({
  name: 'hitl',
  initialState,
  reducers: {
    selectItem: (state, action: PayloadAction<string | null>) => {
      state.selectedId = action.payload;
    },
    setActiveTab: (state, action: PayloadAction<HitlState['activeTab']>) => {
      state.activeTab = action.payload;
    },
    updateItemStatus: (state, action: PayloadAction<{ id: string; status: HitlStatus }>) => {
      const item = state.items.find(i => i.id === action.payload.id);
      if (item) {
        item.status = action.payload.status;
      }
    },
    addItem: (state, action: PayloadAction<HitlItem>) => {
      state.items.unshift(action.payload);
    },
    approveItem: (state, action: PayloadAction<string>) => {
      const item = state.items.find(i => i.id === action.payload);
      if (item) {
        item.status = 'approved';
      }
    },
    rejectItem: (state, action: PayloadAction<{ id: string; reason: string }>) => {
      const item = state.items.find(i => i.id === action.payload.id);
      if (item) {
        item.status = 'rejected';
      }
    },
    snoozeItem: (state, action: PayloadAction<string>) => {
      const item = state.items.find(i => i.id === action.payload);
      if (item) {
        item.status = 'rejected'; // snoozed 처리
      }
    },
  },
});

export const { selectItem, setActiveTab, updateItemStatus, addItem, approveItem, rejectItem, snoozeItem } = hitlSlice.actions;

// 파일 맨 아래 export 아래에 추가
export const selectPendingCount = (state: { hitl: HitlState }) =>
  state.hitl.items.filter(i => i.status === 'pending' || i.status === 'delayed').length;

export const selectCriticalCount = (state: { hitl: HitlState }) =>
  state.hitl.items.filter(i => i.urgency === 'critical' && i.status === 'pending').length;

export default hitlSlice.reducer;