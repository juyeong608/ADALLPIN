import { createSlice, PayloadAction } from '@reduxjs/toolkit';

interface ReportState {
  activeTab: 'template' | 'custom';
  customUploadFileName: string | null;
  customOutputFormat: 'pdf' | 'docx' | 'excel' | 'pptx';
  selectedDataOptions: string[];
  selectedTemplate: 'report' | 'client' | 'internal';
}

const initialState: ReportState = {
  activeTab: 'template',
  customUploadFileName: null,
  customOutputFormat: 'pdf',
  selectedDataOptions: [
    'KPI 요약',
    '채널별 성과',
    '소재 분석',
    '비용 최적화',
    '트렌드',
    '벤치마킹',
    'Goal Pacing'
  ],
  selectedTemplate: 'report',
};

const reportSlice = createSlice({
  name: 'report',
  initialState,
  reducers: {
    setReportTab: (state, action: PayloadAction<'template' | 'custom'>) => {
      state.activeTab = action.payload;
    },
    setCustomFile: (state, action: PayloadAction<string | null>) => {
      state.customUploadFileName = action.payload;
    },
    setCustomOutputFormat: (state, action: PayloadAction<ReportState['customOutputFormat']>) => {
      state.customOutputFormat = action.payload;
    },
    toggleDataOption: (state, action: PayloadAction<string>) => {
      const option = action.payload;
      if (state.selectedDataOptions.includes(option)) {
        state.selectedDataOptions = state.selectedDataOptions.filter(o => o !== option);
      } else {
        state.selectedDataOptions.push(option);
      }
    },
    setSelectedTemplate: (state, action: PayloadAction<ReportState['selectedTemplate']>) => {
      state.selectedTemplate = action.payload;
    },
  },
});

export const {
  setReportTab,
  setCustomFile,
  setCustomOutputFormat,
  toggleDataOption,
  setSelectedTemplate,
} = reportSlice.actions;

export default reportSlice.reducer;