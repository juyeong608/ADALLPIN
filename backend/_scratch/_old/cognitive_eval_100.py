"""Cognitive 레이어 단독 평가 — 100 쿼리 배치.

실행:
    cd backend
    uv run python -m _scratch.cognitive_eval_100

산출물:
    docs/.claude/tests/cognitive_eval_260415.json   (전체 raw)
    docs/.claude/tests/cognitive_eval_260415.csv    (핵심 요약)
"""

from __future__ import annotations

import asyncio
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

# .env 로드
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

from app.dream_agent.cognitive.cognitive_node import cognitive_node  # noqa: E402
from app.dream_agent.states.agent_state import create_initial_state  # noqa: E402


# ─── 100 쿼리 — 6 카테고리 ───
QUERIES: list[tuple[str, str, str, str]] = [
    # (id, category, sub, query)

    # === A. 깊이 (Depth) — 25개 ===
    # A1-A8: brief (짧은 조회)
    ("A01", "depth", "brief", "블루밍글로우 리뷰 감성 어때?"),
    ("A02", "depth", "brief", "감성 알려줘"),
    ("A03", "depth", "brief", "키워드만 뽑아줘"),
    ("A04", "depth", "brief", "리뷰 수 몇 개?"),
    ("A05", "depth", "brief", "긍정 비율만"),
    ("A06", "depth", "brief", "요약 한 줄"),
    ("A07", "depth", "brief", "핵심만 빠르게"),
    ("A08", "depth", "brief", "블루밍글로우 평가 어때?"),
    # A9-A17: standard (기본 분석)
    ("A09", "depth", "standard", "블루밍글로우 리뷰 분석해줘"),
    ("A10", "depth", "standard", "네이버 리뷰 감성 분석"),
    ("A11", "depth", "standard", "리뷰 데이터로 인사이트 뽑아줘"),
    ("A12", "depth", "standard", "감성 분포랑 키워드 알려줘"),
    ("A13", "depth", "standard", "블루밍글로우 제품 평가 정리"),
    ("A14", "depth", "standard", "소비자 반응 파악"),
    ("A15", "depth", "standard", "리뷰 트렌드 확인"),
    ("A16", "depth", "standard", "긍부정 분석"),
    ("A17", "depth", "standard", "소비자 의견 분석"),
    # A18-A25: detailed (상세 보고서)
    ("A18", "depth", "detailed", "블루밍글로우 네이버 리뷰 감성 분석하고 보고서 만들어줘"),
    ("A19", "depth", "detailed", "상세 분석 리포트 작성"),
    ("A20", "depth", "detailed", "전체 인사이트와 권고사항 포함한 보고서"),
    ("A21", "depth", "detailed", "감성 분포, 키워드, 인사이트, 액션 플랜까지 포함해서"),
    ("A22", "depth", "detailed", "마케팅 전략 수립용 상세 리포트"),
    ("A23", "depth", "detailed", "블루밍글로우 리뷰 종합 분석 보고서 PDF로 정리"),
    ("A24", "depth", "detailed", "심층 분석해서 비즈니스 인사이트 도출"),
    ("A25", "depth", "detailed", "모든 관점에서 분석한 최종 보고서"),

    # === B. 대상 명확도 (Entity Clarity) — 15개 ===
    # B1-B5: 브랜드+소스 명시
    ("B01", "entity", "full", "블루밍글로우 네이버 리뷰 감성 분석"),
    ("B02", "entity", "full", "라네즈 유튜브 리뷰 트렌드"),
    ("B03", "entity", "full", "설화수 쿠팡 리뷰 분석"),
    ("B04", "entity", "full", "올리브영에서 블루밍글로우 분석"),
    ("B05", "entity", "full", "카카오 블루밍글로우 광고 성과"),
    # B6-B10: 브랜드만
    ("B06", "entity", "brand_only", "블루밍글로우 분석"),
    ("B07", "entity", "brand_only", "설화수 리뷰 어때"),
    ("B08", "entity", "brand_only", "라네즈 감성 분석"),
    ("B09", "entity", "brand_only", "이니스프리 평가"),
    ("B10", "entity", "brand_only", "닥터지 반응 파악"),
    # B11-B15: 대상 모호/없음
    ("B11", "entity", "missing", "분석해줘"),
    ("B12", "entity", "missing", "리뷰 감성 분석"),
    ("B13", "entity", "missing", "키워드 뽑아줘"),
    ("B14", "entity", "missing", "보고서 만들어줘"),
    ("B15", "entity", "missing", "이거 어때?"),

    # === C. 의도 세분화 (Intent Split) — 15개 ===
    ("C01", "intent", "sentiment_only", "블루밍글로우 감성 점수만"),
    ("C02", "intent", "sentiment_only", "긍부정 비율 알려줘"),
    ("C03", "intent", "keyword_only", "상위 키워드 10개"),
    ("C04", "intent", "keyword_only", "자주 나오는 단어"),
    ("C05", "intent", "insight_only", "핵심 인사이트 5개"),
    ("C06", "intent", "insight_only", "주요 발견점 알려줘"),
    ("C07", "intent", "report_only", "보고서 형태로 정리"),
    ("C08", "intent", "report_only", "마크다운 보고서 작성"),
    ("C09", "intent", "combo", "감성 + 키워드 + 보고서"),
    ("C10", "intent", "combo", "분석, 인사이트, 액션 플랜"),
    ("C11", "intent", "combo", "리뷰 수집부터 PDF까지"),
    ("C12", "intent", "combo", "종합 분석 보고서 + 요약"),
    ("C13", "intent", "collection_only", "네이버 리뷰 수집만"),
    ("C14", "intent", "collection_only", "데이터 가져와줘"),
    ("C15", "intent", "summary_only", "한 줄로 요약"),

    # === D. 도메인 경계 (Domain) — 15개 ===
    ("D01", "domain", "analysis", "리뷰 감성 분석"),
    ("D02", "domain", "analysis", "광고 성과 분석"),
    ("D03", "domain", "analysis", "캠페인 ROAS 확인"),
    ("D04", "domain", "content", "광고 이미지 만들어줘"),
    ("D05", "domain", "content", "소재 3개 생성"),
    ("D06", "domain", "content", "영상 스토리보드 짜줘"),
    ("D07", "domain", "content", "카피 문구 추천"),
    ("D08", "domain", "operation", "예산 배분 조정"),
    ("D09", "domain", "operation", "CPC 최적화"),
    ("D10", "domain", "operation", "타겟 재설정"),
    ("D11", "domain", "inquiry", "ROAS가 뭐야?"),
    ("D12", "domain", "inquiry", "CPC 계산 방법"),
    ("D13", "domain", "ambiguous", "이거 좀 봐줘"),
    ("D14", "domain", "ambiguous", "뭐 할 수 있어?"),
    ("D15", "domain", "ambiguous", "도와줘"),

    # === E. 표현 다양성 (Expression) — 15개 ===
    ("E01", "expression", "question", "블루밍글로우 리뷰 어떻게 나와?"),
    ("E02", "expression", "question", "감성이 어때요?"),
    ("E03", "expression", "question", "긍정이 많아요?"),
    ("E04", "expression", "command", "리뷰 분석하라"),
    ("E05", "expression", "command", "보고서 작성 바람"),
    ("E06", "expression", "command", "감성 분석 진행"),
    ("E07", "expression", "casual", "블루밍글로우 리뷰 좀 봐줘 ㅋㅋ"),
    ("E08", "expression", "casual", "감성 어케 됨?"),
    ("E09", "expression", "casual", "리뷰 상태 어떰"),
    ("E10", "expression", "english", "Analyze Blooming Glow reviews"),
    ("E11", "expression", "english", "Show sentiment for Blooming Glow"),
    ("E12", "expression", "english", "Generate report for Laneige"),
    ("E13", "expression", "typo", "블루밍그로우 리뷰 분석"),
    ("E14", "expression", "typo", "블루밍글루우 감성"),
    ("E15", "expression", "mixed", "Blooming Glow 리뷰 analyze 해줘"),

    # === F. 엣지 케이스 (Edge) — 15개 ===
    ("F01", "edge", "very_long", "블루밍글로우의 최근 30일 네이버 블로그 및 카페 리뷰를 수집해서 긍정/중립/부정 감성 분포를 파악하고, 상위 키워드 10개를 추출한 다음, 경쟁사 대비 차별점을 분석해서 마케팅 전략에 활용 가능한 인사이트를 도출하고, 최종적으로 보고서 형태로 정리해주세요"),
    ("F02", "edge", "very_short", "분석"),
    ("F03", "edge", "very_short", "리뷰"),
    ("F04", "edge", "very_short", "."),
    ("F05", "edge", "numeric", "300개"),
    ("F06", "edge", "multi_request", "감성 분석하고 키워드 뽑고 보고서 만들고 요약도 해줘"),
    ("F07", "edge", "negation", "보고서 빼고 감성만"),
    ("F08", "edge", "negation", "키워드 말고 다른 거"),
    ("F09", "edge", "comparison", "블루밍글로우 vs 라네즈 비교"),
    ("F10", "edge", "temporal", "지난 주 대비 이번 주 변화"),
    ("F11", "edge", "conditional", "긍정 비율이 70% 넘으면 보고서"),
    ("F12", "edge", "meta", "지난번에 했던 분석 다시"),
    ("F13", "edge", "meta", "지금까지 요약 보여줘"),
    ("F14", "edge", "empty_like", "   "),
    ("F15", "edge", "out_of_scope", "오늘 점심 뭐 먹지?"),
]


async def run_one(idx: int, q_tuple: tuple[str, str, str, str]) -> dict:
    qid, cat, sub, query = q_tuple
    state = create_initial_state(
        session_id=f"eval_{qid}",
        user_input=query,
        language="ko",
        user_id="eval",
    )

    t0 = perf_counter()
    cog: dict = {}
    intent: dict = {}
    entities: list = []
    ambiguity: dict = {}
    confidence = None
    goto = None
    error = None
    try:
        result = await cognitive_node(state)
        # langgraph Command 또는 dict 반환 모두 대응
        update = getattr(result, "update", None)
        if update is None and isinstance(result, dict):
            update = result
        goto = getattr(result, "goto", None)
        update = update or {}
        cog = update.get("cognitive_result", {}) or {}
        if isinstance(cog, dict):
            intent = cog.get("intent", {}) or {}
            entities = cog.get("entities", []) or []
            ambiguity = cog.get("ambiguity", {}) or {}
            confidence = cog.get("confidence")
    except Exception as e:
        error = f"{type(e).__name__}: {e}"

    elapsed_ms = (perf_counter() - t0) * 1000.0
    print(f"[{idx+1:03}/100] {qid} ({cat}/{sub}) — {intent.get('domain', '?')}/{intent.get('category', '?')} — {elapsed_ms:.0f}ms")

    return {
        "id": qid,
        "category": cat,
        "sub": sub,
        "query": query,
        "intent": intent,
        "entities": entities,
        "ambiguity": ambiguity,
        "confidence": confidence,
        "goto": goto,
        "cognitive_result_raw": cog,
        "duration_ms": round(elapsed_ms, 1),
        "error": error,
    }


async def main() -> None:
    print(f"Cognitive 평가 시작: {len(QUERIES)}개 쿼리\n")
    t_start = perf_counter()

    # 동시 5개씩 배치 (API rate limit 고려)
    SEM = asyncio.Semaphore(5)

    async def guarded(idx, q):
        async with SEM:
            return await run_one(idx, q)

    results = await asyncio.gather(*[guarded(i, q) for i, q in enumerate(QUERIES)])
    total_ms = (perf_counter() - t_start) * 1000.0

    # 저장
    out_dir = ROOT / "docs" / ".claude" / "tests"
    out_dir.mkdir(parents=True, exist_ok=True)

    ts = datetime.now(timezone.utc).strftime("%y%m%d")
    json_path = out_dir / f"cognitive_eval_{ts}.json"
    csv_path = out_dir / f"cognitive_eval_{ts}.csv"

    # JSON (전체 raw)
    payload = {
        "meta": {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "total_queries": len(QUERIES),
            "total_duration_ms": round(total_ms, 1),
            "avg_duration_ms": round(total_ms / len(QUERIES), 1),
            "model": "gpt-4o",
        },
        "results": results,
    }
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nJSON 저장: {json_path} ({json_path.stat().st_size / 1024:.1f} KB)")

    # CSV (핵심 요약)
    with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "id", "category", "sub", "query",
            "domain", "category_intent", "subcategory",
            "entities_count", "entity_types",
            "ambiguity_severity", "ambiguity_rules",
            "confidence", "duration_ms", "error",
        ])
        for r in results:
            intent = r["intent"] or {}
            entities = r["entities"] or []
            ambig = r["ambiguity"] or {}
            writer.writerow([
                r["id"], r["category"], r["sub"], r["query"],
                intent.get("domain", ""),
                intent.get("category", ""),
                intent.get("subcategory", ""),
                len(entities),
                "|".join(e.get("type", "") for e in entities if isinstance(e, dict)),
                ambig.get("severity", ""),
                "|".join(ambig.get("rules", [])) if isinstance(ambig.get("rules"), list) else "",
                r["confidence"],
                r["duration_ms"],
                r["error"] or "",
            ])
    print(f"CSV 저장:  {csv_path}")

    # 간단 통계
    print("\n=== 집계 ===")
    print(f"총 실행 시간: {total_ms / 1000:.1f}초")
    print(f"평균 시간: {total_ms / len(QUERIES):.0f}ms/쿼리")
    errors = sum(1 for r in results if r.get("error"))
    print(f"오류: {errors}/{len(QUERIES)}")

    domain_count: dict[str, int] = {}
    for r in results:
        d = (r["intent"] or {}).get("domain", "?")
        domain_count[d] = domain_count.get(d, 0) + 1
    print(f"\nDomain 분포:")
    for d, c in sorted(domain_count.items(), key=lambda x: -x[1]):
        print(f"  {d}: {c}")


if __name__ == "__main__":
    import platform
    if platform.system() == "Windows":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
