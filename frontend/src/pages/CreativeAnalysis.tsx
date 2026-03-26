import { useSelector, useDispatch } from 'react-redux';
import { RootState } from '../app/store';
import { Badge } from '../components/common/Badge';
import { ProgressBar } from '../components/common/ProgressBar';
import { CreativeOptimizePanel } from '../components/creative/CreativeOptimizePanel';
import { AlertTriangle } from 'lucide-react';
import { setSelectedCreative } from '../features/creative/creativeSlice';

const getCreativeImageSrc = (name: string): string | null => {
  if (name.includes('N-02') || name.includes('N02'))
    return '/N02_spring_campaign_naver_250x250.png';
  if (name.includes('G-01') || name.includes('G01'))
    return '/G01_skin2534_google_responsive.png';
  if (name.includes('K-03') || name.includes('K03'))
    return '/K03_kakaoB_kakao_1200x628.png';
  if (name.includes('M-04') || name.includes('M04'))
    return '/M04_toner_sale_meta_1080x1080.png';
  return null;
};

export const CreativeAnalysis: React.FC = () => {
  const dispatch = useDispatch();
  const { abTestResults, selectedCreativeId } = useSelector((state: RootState) => state.creative);
  const clientData = useSelector((state: RootState) => state.client.currentClientData);

  const creatives = clientData?.creatives || [];

  const selectedCreative = creatives.find(c => c.id === selectedCreativeId) || null;

  const getFrequencyColor = (freq: number) => {
    if (freq < 2) return 'text-success';
    if (freq < 3.5) return 'text-warning';
    return 'text-danger';
  };

  const getStatusBadgeVariant = (status: string) => {
    switch (status) {
      case 'winner': return 'success';
      case 'monitoring': return 'warning';
      case 'replace': return 'danger';
      default: return 'gray';
    }
  };

  return (
    <div className="flex h-full relative">
      <div className={`flex-1 p-6 transition-all duration-300 ${selectedCreativeId ? 'mr-80' : ''}`}>
        {/* 소재 카드 그리드 */}
        <div className="grid grid-cols-4 gap-4 mb-6">
          {creatives.slice(0, 4).map(creative => (
            <div
              key={creative.id}
              onClick={() => dispatch(setSelectedCreative(creative.id))}
              className={`bg-white rounded-lg shadow border-2 cursor-pointer transition-all hover:shadow-lg ${
                creative.status === 'winner' ? 'border-success' :
                creative.status === 'replace' ? 'border-danger' : 'border-gray-200'
              } ${selectedCreativeId === creative.id ? 'ring-2 ring-luminous-blue' : ''}`}
            >
              {(() => {
                const imageSrc = getCreativeImageSrc(creative.name);
                if (imageSrc) {
                  return (
                    <>
                      <img
                        src={imageSrc}
                        alt={creative.name}
                        className="w-full h-48 object-cover rounded-t-lg"
                        onError={(e) => {
                          const target = e.target as HTMLImageElement;
                          target.style.display = 'none';
                          const fallback = target.nextElementSibling as HTMLDivElement;
                          if (fallback) fallback.style.display = 'flex';
                        }}
                      />
                      <div className={`h-48 items-center justify-center ${
                        creative.channel === 'naver' ? 'bg-naver/10' :
                        creative.channel === 'kakao' ? 'bg-kakao/10' :
                        creative.channel === 'meta' ? 'bg-meta/10' : 'bg-google/10'
                      } hidden rounded-t-lg`}>
                        <span className="text-gray-400">Preview</span>
                      </div>
                    </>
                  );
                } else {
                  return (
                    <div className={`h-48 flex items-center justify-center ${
                      creative.channel === 'naver' ? 'bg-naver/10' :
                      creative.channel === 'kakao' ? 'bg-kakao/10' :
                      creative.channel === 'meta' ? 'bg-meta/10' : 'bg-google/10'
                    } rounded-t-lg`}>
                      <span className="text-gray-400">Preview</span>
                    </div>
                  );
                }
              })()}
              <div className="p-3">
                <div className="flex justify-between items-start mb-2">
                  <h4 className="font-semibold text-sm">{creative.name}</h4>
                  <Badge variant={getStatusBadgeVariant(creative.status)} size="sm">
                    {creative.status}
                  </Badge>
                </div>
                <p className="text-xs text-gray-500 mb-2">{creative.spec}</p>

                <div className="space-y-1 text-xs">
                  <div className="flex justify-between">
                    <span className="text-gray-500">CTR/CVR</span>
                    <span className="font-semibold">{creative.ctr}% / {creative.cvr}%</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-500">ROAS</span>
                    <span className="font-semibold">{creative.roas}%</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-500">CPA</span>
                    <span className="font-semibold">₩{creative.cpa.toLocaleString()}</span>
                  </div>
                </div>

                <div className="mt-2">
                  <div className="flex justify-between text-xs mb-1">
                    <span>피로도</span>
                    <span className={getFrequencyColor(creative.frequency)}>
                      {creative.frequency}
                    </span>
                  </div>
                  <ProgressBar
                    value={(creative.frequency / 5) * 100}
                    color={creative.frequency < 2 ? 'green' : creative.frequency < 3.5 ? 'amber' : 'red'}
                    height="sm"
                  />
                </div>
              </div>
            </div>
          ))}
        </div>

        {/* 소재 테이블 */}
        <div className="bg-white rounded-lg shadow border border-gray-200 mb-6">
        <div className="px-6 py-4 border-b border-gray-200">
          <h3 className="text-lg font-semibold">소재 성과 상세</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-gray-200">
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">소재명</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">매체</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">규격</th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">CTR</th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">CVR</th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">CPC</th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">ROAS</th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">CPA</th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">Freq</th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">집행일</th>
                <th className="px-6 py-3 text-center text-xs font-medium text-gray-500 uppercase">상태</th>
                <th className="px-6 py-3 text-center text-xs font-medium text-gray-500 uppercase">액션</th>
              </tr>
            </thead>
            <tbody>
              {creatives.map(creative => (
                <tr
                  key={creative.id}
                  onClick={() => dispatch(setSelectedCreative(creative.id))}
                  className={`border-b border-gray-100 hover:bg-gray-50 cursor-pointer ${
                    creative.status === 'replace' ? 'bg-danger-bg' : ''
                  } ${selectedCreativeId === creative.id ? 'bg-luminous-blue/5' : ''}`}
                >
                  <td className="px-6 py-4 font-medium">{creative.name}</td>
                  <td className="px-6 py-4">{creative.channel}</td>
                  <td className="px-6 py-4">{creative.spec}</td>
                  <td className="px-6 py-4 text-right">{creative.ctr}%</td>
                  <td className="px-6 py-4 text-right">{creative.cvr}%</td>
                  <td className="px-6 py-4 text-right">₩{creative.cpc?.toLocaleString() || '0'}</td>
                  <td className="px-6 py-4 text-right">{creative.roas}%</td>
                  <td className="px-6 py-4 text-right">₩{creative.cpa.toLocaleString()}</td>
                  <td className={`px-6 py-4 text-right ${getFrequencyColor(creative.frequency)}`}>
                    {creative.frequency}
                  </td>
                  <td className="px-6 py-4 text-right">{creative.days}일</td>
                  <td className="px-6 py-4 text-center">
                    <Badge variant={getStatusBadgeVariant(creative.status)}>
                      {creative.status}
                    </Badge>
                  </td>
                  <td className="px-6 py-4 text-center">
                    {creative.status === 'winner' ? (
                      <button className="text-luminous-blue hover:text-amore-blue text-sm">예산 증액 →</button>
                    ) : creative.status === 'replace' ? (
                      <button className="text-danger hover:text-danger-dark text-sm">교체 예약 →</button>
                    ) : (
                      <button className="text-muted-foreground hover:text-foreground text-sm">새 소재 →</button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* A/B 테스트 & 소재 교체 이력 */}
      <div className="grid grid-cols-2 gap-6">
        {/* A/B 테스트 결과 */}
        {abTestResults && (
          <div className="bg-white rounded-lg shadow border border-gray-200 p-6">
            <h3 className="text-lg font-semibold mb-4">A/B 테스트 결과</h3>
            <div className="grid grid-cols-2 gap-4">
              <div className={`p-4 rounded-lg ${abTestResults.winner === 'A' ? 'bg-success-bg border-2 border-success' : 'bg-gray-50'}`}>
                <h4 className="font-semibold text-sm mb-3">{abTestResults.variantA.name}</h4>
                <div className="space-y-2">
                  <div className="flex justify-between text-sm">
                    <span>CTR</span>
                    <span className="font-semibold">{abTestResults.variantA.ctr}%</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span>CVR</span>
                    <span className="font-semibold">{abTestResults.variantA.cvr}%</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span>ROAS</span>
                    <span className="font-semibold">{abTestResults.variantA.roas}%</span>
                  </div>
                </div>
              </div>
              <div className={`p-4 rounded-lg ${abTestResults.winner === 'B' ? 'bg-success-bg border-2 border-success' : 'bg-gray-50'}`}>
                <h4 className="font-semibold text-sm mb-3">{abTestResults.variantB.name}</h4>
                <div className="space-y-2">
                  <div className="flex justify-between text-sm">
                    <span>CTR</span>
                    <span className="font-semibold">{abTestResults.variantB.ctr}%</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span>CVR</span>
                    <span className="font-semibold">{abTestResults.variantB.cvr}%</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span>ROAS</span>
                    <span className="font-semibold">{abTestResults.variantB.roas}%</span>
                  </div>
                </div>
              </div>
            </div>
            <div className="mt-4 p-3 bg-success-bg border border-success/30 rounded">
              <p className="text-sm text-success-dark">
                <strong>AI 판정:</strong> A안 CTR +23% 우위 · 신뢰도 {abTestResults.confidence}%
              </p>
            </div>
            <div className="flex gap-2 mt-4">
              <button className="flex-1 bg-luminous-blue text-white py-2 rounded-lg text-sm font-medium hover:bg-amore-blue">
                A안 단독 전환 (사용자 개입)
              </button>
              <button className="flex-1 bg-gray-200 text-gray-700 py-2 rounded-lg text-sm font-medium hover:bg-gray-300">
                계속 테스트
              </button>
            </div>
          </div>
        )}

        {/* 소재 교체 이력 */}
        <div className="bg-white rounded-lg shadow border border-gray-200 p-6">
          <h3 className="text-lg font-semibold mb-4">소재 교체 이력</h3>
          <div className="space-y-3">
            <div className="flex gap-3">
              <div className="w-2 h-2 bg-success rounded-full mt-1.5 flex-shrink-0" />
              <div className="flex-1">
                <p className="text-sm font-medium">네이버 배너 교체 완료</p>
                <p className="text-xs text-gray-500 mt-1">3/15 · CTR 2.1% → 4.8% (+128%)</p>
              </div>
            </div>
            <div className="flex gap-3">
              <div className="w-2 h-2 bg-luminous-blue rounded-full mt-1.5 flex-shrink-0" />
              <div className="flex-1">
                <p className="text-sm font-medium">메타 동영상 소재 추가</p>
                <p className="text-xs text-gray-500 mt-1">3/13 · 신규 타겟 그룹 대상</p>
              </div>
            </div>
            <div className="flex gap-3">
              <div className="w-2 h-2 bg-warning rounded-full mt-1.5 flex-shrink-0" />
              <div className="flex-1">
                <p className="text-sm font-medium">카카오 와이드 배너 A/B 테스트 시작</p>
                <p className="text-xs text-gray-500 mt-1">3/10 · 2개 버전 동시 집행</p>
              </div>
            </div>
          </div>
          <div className="mt-4 p-3 bg-danger-bg border border-danger/30 rounded">
            <p className="text-sm text-danger flex items-center gap-2">
              <AlertTriangle className="w-4 h-4" />
              <strong>AI 권고:</strong> #M-04 소재 즉시 교체 필요 (Freq 4.7)
            </p>
            <button className="mt-2 text-luminous-blue hover:text-amore-blue text-sm font-medium">
              새 소재 AI 생성 요청 →
            </button>
          </div>
        </div>
      </div>
    </div>

    {/* 우측 슬라이드 패널 */}
    <div
        className={`fixed right-0 top-16 h-[calc(100vh-4rem)] transform transition-transform duration-300 z-40 ${
          selectedCreativeId ? 'translate-x-0' : 'translate-x-full'
        }`}
      >
        <CreativeOptimizePanel
          creative={selectedCreative}
          onClose={() => dispatch(setSelectedCreative(null))}
        />
      </div>
    </div>
  );
};