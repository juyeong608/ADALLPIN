import { createSlice, PayloadAction } from '@reduxjs/toolkit';
import { getClientData, MOCK_CLIENT_LIST } from '../../constants/mock';
import type { ClientData } from '../../types';

interface ClientState {
  selectedClient: string;
  currentClientData: ClientData | null;
  clientList: string[];
  isPortfolioView: boolean;
}

const initialState: ClientState = {
  selectedClient: '코스모스 뷰티',
  currentClientData: getClientData('코스모스 뷰티'),
  clientList: MOCK_CLIENT_LIST,
  isPortfolioView: false,
};

const clientSlice = createSlice({
  name: 'client',
  initialState,
  reducers: {
    selectClient: (state, action: PayloadAction<string>) => {
      state.selectedClient = action.payload;
      if (action.payload === '전체 포트폴리오') {
        state.isPortfolioView = true;
        state.currentClientData = null;
      } else {
        state.isPortfolioView = false;
        state.currentClientData = getClientData(action.payload);
      }
    },
  },
});

export const { selectClient } = clientSlice.actions;
export default clientSlice.reducer;