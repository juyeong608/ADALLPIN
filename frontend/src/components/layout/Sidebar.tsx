import React from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import {
  Home,
  BarChart3,
  Image,
  UserCheck,
  Briefcase,
  MessageSquare,
  DollarSign,
  TrendingUp,
  FileText,
  Settings,
  HelpCircle,
  LogOut,
} from 'lucide-react';

export const Sidebar: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();

  const menuItems = [
    { icon: Home, label: '홈', path: '/dashboard' },
    { icon: MessageSquare, label: '에이전트', path: '/agent' },
    { icon: BarChart3, label: '분석', path: '/analysis' },
    { icon: Image, label: '소재', path: '/creatives' },
    { icon: UserCheck, label: 'HITL', path: '/hitl' },
    { icon: Briefcase, label: '포트폴리오', path: '/portfolio' },
    { icon: DollarSign, label: '비용최적화', path: '/cost' },
    { icon: TrendingUp, label: '성과분석', path: '/performance' },
    { icon: FileText, label: '리포트', path: '/report' },
  ];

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
                  ? 'text-white bg-gray-800 border-l-2 border-blue-500'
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