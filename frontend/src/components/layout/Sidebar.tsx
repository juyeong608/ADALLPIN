import React from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { useSelector } from 'react-redux';
import { RootState } from '../../app/store';
import {
  Home,
  BarChart3,
  Image,
  UserCheck,
  Briefcase,
  MessageSquare,
  DollarSign,
  FileText,
  Settings,
  HelpCircle,
  LogOut,
} from 'lucide-react';

export const Sidebar: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const isPortfolioView = useSelector((state: RootState) => state.client.isPortfolioView);

  // 포트폴리오 뷰일 때 보여줄 메뉴
  const portfolioMenuItems = [
    { icon: Briefcase, label: '포트폴리오', path: '/portfolio' },
    { icon: BarChart3, label: '채널 분석', path: '/analysis' },
    { icon: UserCheck, label: '사용자 개입', path: '/hitl' },
    { icon: FileText, label: '리포트', path: '/report' },
  ];

  // 개별 클라이언트 선택 시 보여줄 메뉴
  const clientMenuItems = [
    { icon: Home, label: '대시보드', path: '/dashboard' },
    { icon: BarChart3, label: '채널 분석', path: '/analysis' },
    { icon: Image, label: '소재 분석', path: '/creatives' },
    { icon: UserCheck, label: '사용자 개입', path: '/hitl' },
    { icon: MessageSquare, label: '에이전트', path: '/agent' },
    { icon: DollarSign, label: '비용 최적화', path: '/cost' },
    { icon: FileText, label: '리포트', path: '/report' },
  ];

  const menuItems = isPortfolioView ? portfolioMenuItems : clientMenuItems;

  const bottomItems = [
    { icon: Settings, label: '설정' },
    { icon: HelpCircle, label: '도움말' },
    { icon: LogOut, label: '로그아웃' },
  ];

  return (
    <div className="w-20 bg-gray-900 h-full flex flex-col">
      <div className="flex-1 py-2 overflow-y-auto">
        {menuItems.map((item, index) => {
          const isActive = location.pathname === item.path;
          return (
            <button
              key={index}
              onClick={() => navigate(item.path)}
              className={`w-full py-2.5 flex flex-col items-center gap-0.5 transition-colors ${
                isActive
                  ? 'text-white bg-gray-800 border-l-2 border-accent'
                  : 'text-gray-400 hover:text-white hover:bg-gray-800'
              }`}
              title={item.label}
            >
              <item.icon className="w-4 h-4" />
              <span className="text-[10px] leading-tight">{item.label}</span>
            </button>
          );
        })}
      </div>

      <div className="border-t border-gray-700 py-4">
        {bottomItems.map((item, index) => (
          <button
            key={index}
            className="w-full py-3 flex justify-center text-gray-400 hover:text-white hover:bg-gray-800 transition-colors"
            title={item.label}
          >
            <item.icon className="w-5 h-5" />
          </button>
        ))}
      </div>
    </div>
  );
};