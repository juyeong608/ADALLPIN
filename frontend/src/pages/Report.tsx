import React, { useState } from 'react';
import { useSelector, useDispatch } from 'react-redux';
import { RootState } from '../app/store';
import { CustomTemplateTab } from '../components/report/CustomTemplateTab';
import { FileText, Upload, Download, CheckSquare } from 'lucide-react';

export const Report: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'template' | 'custom'>('template');
  const [selectedTemplate, setSelectedTemplate] = useState<'report' | 'client' | 'internal'>('report');
  const [selectedOptions, setSelectedOptions] = useState<string[]>([
    'KPI 요약', '채널별 성과', '소재 분석', '비용 최적화', '트렌드', '벤치마킹', 'Goal Pacing'
  ]);

  const toggleOption = (option: string) => {
    setSelectedOptions(prev =>
      prev.includes(option)
        ? prev.filter(o => o !== option)
        : [...prev, option]
    );
  };

  return (
    <div className="p-6">
      {/* 탭 네비게이션 */}
      <div className="bg-white rounded-t-lg shadow border border-gray-200">
        <div className="flex border-b border-gray-200">
          <button
            onClick={() => setActiveTab('template')}
            className={`flex-1 px-6 py-3 text-sm font-medium transition-colors ${
              activeTab === 'template'
                ? 'text-indigo-600 border-b-2 border-indigo-600 bg-indigo-50'
                : 'text-gray-600 hover:text-gray-800 hover:bg-gray-50'
            }`}
          >
            <div className="flex items-center justify-center gap-2">
              <FileText className="w-4 h-4" />
              기본 템플릿
            </div>
          </button>
          <button
            onClick={() => setActiveTab('custom')}
            className={`flex-1 px-6 py-3 text-sm font-medium transition-colors ${
              activeTab === 'custom'
                ? 'text-indigo-600 border-b-2 border-indigo-600 bg-indigo-50'
                : 'text-gray-600 hover:text-gray-800 hover:bg-gray-50'
            }`}
          >
            <div className="flex items-center justify-center gap-2">
              <Upload className="w-4 h-4" />
              내 양식으로 생성
            </div>
          </button>
        </div>
      </div>

      {/* 탭 컨텐츠 */}
      <div className="bg-white rounded-b-lg shadow border-x border-b border-gray-200 p-6">
        {activeTab === 'template' && (
          <div className="space-y-6">
            <h3 className="text-lg font-semibold">기본 템플릿</h3>

            {/* 템플릿 선택 */}
            <div className="grid grid-cols-3 gap-4">
              <button
                onClick={() => setSelectedTemplate('report')}
                className={`p-6 rounded-lg border-2 transition-all ${
                  selectedTemplate === 'report'
                    ? 'border-indigo-600 bg-indigo-50'
                    : 'border-gray-200 hover:border-gray-300'
                }`}
              >
                <FileText className={`w-8 h-8 mx-auto mb-3 ${
                  selectedTemplate === 'report' ? 'text-indigo-600' : 'text-gray-400'
                }`} />
                <h4 className="font-medium text-sm mb-1">성과 보고서</h4>
                <p className="text-xs text-gray-500">주간/월간 정기 보고용</p>
              </button>

              <button
                onClick={() => setSelectedTemplate('client')}
                className={`p-6 rounded-lg border-2 transition-all ${
                  selectedTemplate === 'client'
                    ? 'border-indigo-600 bg-indigo-50'
                    : 'border-gray-200 hover:border-gray-300'
                }`}
              >
                <FileText className={`w-8 h-8 mx-auto mb-3 ${
                  selectedTemplate === 'client' ? 'text-indigo-600' : 'text-gray-400'
                }`} />
                <h4 className="font-medium text-sm mb-1">클라이언트 보고서</h4>
                <p className="text-xs text-gray-500">대외 발송용 요약본</p>
              </button>

              <button
                onClick={() => setSelectedTemplate('internal')}
                className={`p-6 rounded-lg border-2 transition-all ${
                  selectedTemplate === 'internal'
                    ? 'border-indigo-600 bg-indigo-50'
                    : 'border-gray-200 hover:border-gray-300'
                }`}
              >
                <FileText className={`w-8 h-8 mx-auto mb-3 ${
                  selectedTemplate === 'internal' ? 'text-indigo-600' : 'text-gray-400'
                }`} />
                <h4 className="font-medium text-sm mb-1">내부 분석 보고서</h4>
                <p className="text-xs text-gray-500">상세 데이터 포함</p>
              </button>
            </div>

            {/* 포함할 데이터 선택 */}
            <div>
              <h4 className="font-medium text-sm mb-3">포함할 데이터 선택</h4>
              <div className="grid grid-cols-2 gap-3">
                {['KPI 요약', '채널별 성과', '소재 분석', '비용 최적화', '트렌드', '벤치마킹', 'Goal Pacing'].map(option => (
                  <label
                    key={option}
                    className="flex items-center gap-3 p-3 border border-gray-200 rounded-lg hover:bg-gray-50 cursor-pointer"
                  >
                    <input
                      type="checkbox"
                      checked={selectedOptions.includes(option)}
                      onChange={() => toggleOption(option)}
                      className="w-4 h-4 text-indigo-600 rounded focus:ring-indigo-500"
                    />
                    <span className="text-sm font-medium">{option}</span>
                  </label>
                ))}
              </div>
            </div>

            {/* 출력 형식 */}
            <div>
              <h4 className="font-medium text-sm mb-3">출력 형식</h4>
              <div className="flex gap-3">
                {['PDF', 'PPT', 'EXCEL'].map(format => (
                  <button
                    key={format}
                    className="px-6 py-2 border border-gray-300 rounded-lg text-sm font-medium hover:bg-gray-50"
                  >
                    {format}
                  </button>
                ))}
              </div>
            </div>

            {/* 생성 버튼 */}
            <div className="flex gap-3">
              <button className="flex-1 bg-indigo-600 text-white py-3 rounded-lg font-medium hover:bg-indigo-700 transition-colors flex items-center justify-center gap-2">
                <Download className="w-4 h-4" />
                보고서 생성 ({selectedOptions.length}개 항목)
              </button>
              <button className="px-6 py-3 bg-gray-200 text-gray-700 rounded-lg font-medium hover:bg-gray-300 transition-colors">
                미리보기
              </button>
            </div>

            {/* 최근 생성 이력 */}
            <div className="border-t border-gray-200 pt-6">
              <h4 className="font-medium text-sm mb-3">최근 생성 이력</h4>
              <div className="space-y-2">
                <div className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                  <div>
                    <p className="text-sm font-medium">3월 2주차 주간 보고서</p>
                    <p className="text-xs text-gray-500">2024.03.15 14:30 · PDF · 12페이지</p>
                  </div>
                  <button className="text-blue-600 hover:text-blue-700 text-sm font-medium">다운로드</button>
                </div>
                <div className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                  <div>
                    <p className="text-sm font-medium">2월 월간 성과 보고서</p>
                    <p className="text-xs text-gray-500">2024.03.01 10:00 · PPT · 24페이지</p>
                  </div>
                  <button className="text-blue-600 hover:text-blue-700 text-sm font-medium">다운로드</button>
                </div>
              </div>
            </div>
          </div>
        )}

        {activeTab === 'custom' && <CustomTemplateTab />}
      </div>
    </div>
  );
};