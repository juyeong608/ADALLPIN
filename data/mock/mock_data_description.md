# Mock Data Description

블루밍글로우(BLOOMING GLOW) 화장품 브랜드의 광고 마케팅 데이터셋.
원본: `mock_data.xlsx` (12개 시트) → 시트별 CSV 분리.

## Files

| File | Description | Rows | Columns |
|------|-------------|------|---------|
| `mock_data_company_info.csv` | 기업 개요 (기업명, 설립일, 대표 등 기본 정보) | 15 | 2 |
| `mock_data_products.csv` | 상품 카탈로그 (상품ID, 카테고리, 상품명, 가격, 성분, 타겟, 월판매량 등) | 31 | 11 |
| `mock_data_campaigns.csv` | 캠페인 목록 (캠페인ID, 유형, 기간, 예산, 목표ROAS, 목표CPA 등) | 21 | 13 |
| `mock_data_creatives.csv` | 광고 소재 상세 (소재ID, 매체, CTR, CVR, CPC, ROAS, 카피, AI 스코어, 피로도 등) | 47 | 27 |
| `mock_data_channel_performance.csv` | 매체별 성과 요약 (네이버/카카오/메타/구글별 노출, 클릭, 전환, ROAS 등) | 6 | 10 |
| `mock_data_daily_performance.csv` | 일별 상세 성과 (날짜, 매체, 캠페인별 노출/클릭/전환/CPC/ROAS/CPA 등) | 5,329 | 15 |
| `mock_data_conversion_funnel.csv` | 전환 퍼널 (노출→클릭→장바구니→구매 단계별 유입수, 전환율) | 21 | 5 |
| `mock_data_ab_tests.csv` | A/B 테스트 결과 (A/B안 CTR, CVR, ROAS 비교, 승자, 신뢰도) | 9 | 14 |
| `mock_data_budget_allocation.csv` | 예산 배분 현황 (캠페인별 매체 예산 배분, 집행률) | 9 | 8 |
| `mock_data_keyword_performance.csv` | 키워드별 성과 (키워드, 노출, 클릭, 전환, CPC, ROAS, 품질지수 등) | 21 | 18 |
| `mock_data_retention.csv` | 리텐션/재구매 (매체별 7/14/30일 재방문율, 재구매 주기, 재구매율) | 5 | 6 |
| `mock_data_review_trends.csv` | 리뷰 데이터 (리뷰 텍스트, 별점, 감성, 키워드, 출처 등) | 36 | 15 |

## Encoding

- UTF-8 with BOM (`utf-8-sig`)

## Data Period

- 일별 성과: 2024-10 ~ 2025-03
- 리뷰: 2025-02 ~ 2025-03
- 캠페인: 2025-03 ~ 2025-04
