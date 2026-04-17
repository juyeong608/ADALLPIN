"""Sprint 9 — 3 모델 × 2 난이도 성능 비교

모델: gpt-5, gpt-5.4-mini, gpt-5.4-nano
난이도: simple (2~3줄) / complex (4~5줄)

실행:
    cd backend
    uv run python -m _scratch.sprint9_model_comparison
"""

from __future__ import annotations

import asyncio
import json
import uuid
from pathlib import Path
from time import perf_counter

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

from app.dream_agent.llm_manager.config import LAYER_CONFIGS  # noqa: E402
from app.dream_agent.system_graph.builder import build_graph  # noqa: E402

OUT_DIR = ROOT / "docs" / ".claude" / "4layer_system"

# ─── 모델 프로필 ───

PROFILES = {
    "gpt-5": "gpt-5",
    "gpt-5.4-mini": "gpt-5.4-mini",
    "gpt-5.4-nano": "gpt-5.4-nano",
}

# ─── 쿼리 셋 (단순 5 + 복잡 5) ───

QUERIES: list[dict] = [
    # ═══ 단순 (simple, 2~3줄) ═══
    {"id": "S1", "level": "simple", "q": "블루밍글로우 리뷰 감성 어때?",
     "exp": {"brand": "블루밍글로우", "depth": "brief", "tasks_has": ["sentiment_analysis"]}},
    {"id": "S2", "level": "simple", "q": "블루밍글로우 키워드만 뽑아줘",
     "exp": {"brand": "블루밍글로우", "depth": "brief", "tasks_has": ["keyword_extraction"]}},
    {"id": "S3", "level": "simple", "q": "ROAS가 뭐야?",
     "exp": {"tasks_has": ["factual_lookup"], "depth": "brief"}},
    {"id": "S4", "level": "simple", "q": "블루밍글로우 여름 광고 이미지 3종 만들어줘",
     "exp": {"brand": "블루밍글로우", "tasks_has": ["image_generation"]}},
    {"id": "S5", "level": "simple", "q": "분석해줘",
     "exp": {"brand_null": True, "ambiguous": True}},

    # ═══ 복잡 (complex, 4~5줄) ═══
    {"id": "C1", "level": "complex",
     "q": "블루밍글로우 네이버 리뷰 감성 분석하고 상세 보고서 PDF로 만들어줘",
     "exp": {"brand": "블루밍글로우", "source": "naver", "depth": "detailed",
             "output_format": "pdf", "tasks_has": ["sentiment_analysis", "report_generation"]}},
    {"id": "C2", "level": "complex",
     "q": "블루밍글로우 리뷰 분석하고 그 결과 기반으로 광고 이미지 3종도 만들어줘",
     "exp": {"brand": "블루밍글로우", "tasks_min": 2}},
    {"id": "C3", "level": "complex",
     "q": "블루밍글로우 vs 라네즈 리뷰 비교 분석해서 경쟁사 대비 강점과 약점을 인사이트로 정리하고 마케팅 전략 제안까지 보고서로 만들어줘",
     "exp": {"brand": "블루밍글로우", "depth": "detailed",
             "tasks_has": ["competitor_comparison"]}},
    {"id": "C4", "level": "complex",
     "q": "블루밍글로우 지난 3개월 네이버 리뷰 감성 트렌드 분석하고 키워드 변화 추이도 같이 봐줘. 부정 리뷰 원인 분석해서 개선 방안까지 보고서로 만들어줘",
     "exp": {"brand": "블루밍글로우", "depth": "detailed", "tasks_min": 2}},
    {"id": "C5", "level": "complex",
     "q": "블루밍글로우 CICA 수분크림 네이버 리뷰 통합 분석하고 감성 키워드 인사이트 종합해서 30대 여성 타겟 여름 캠페인 슬로건 5개랑 광고 이미지 3종도 만들어줘",
     "exp": {"brand": "블루밍글로우", "tasks_min": 3}},
]


# ─── 체크 ───

def check_result(q: dict, state: dict) -> dict:
    exp = q["exp"]
    sq = state.get("structured_query") or {}
    plan = state.get("plan") or {}
    resp = state.get("response") or {}
    exec_r = state.get("execution_result") or {}

    targets = sq.get("targets", {}) or {}
    goal = sq.get("goal", {}) or {}
    tasks = sq.get("tasks", []) or []
    meta = sq.get("meta", {}) or {}
    task_ids = [t.get("id") for t in tasks if isinstance(t, dict)]

    checks = {}
    reasons = []

    # Pydantic
    try:
        from app.dream_agent.schemas.structured_query import StructuredQuery
        StructuredQuery.model_validate(sq)
        checks["pydantic"] = True
    except Exception:
        checks["pydantic"] = False
        reasons.append("pydantic fail")

    # brand
    if "brand" in exp:
        checks["brand"] = (targets.get("brand") == exp["brand"])
        if not checks["brand"]:
            reasons.append(f"brand: got {targets.get('brand')}")
    elif "brand_null" in exp:
        checks["brand"] = (targets.get("brand") is None)

    # depth
    if "depth" in exp:
        checks["depth"] = (goal.get("depth") == exp["depth"])
        if not checks["depth"]:
            reasons.append(f"depth: got {goal.get('depth')}")

    # tasks
    if "tasks_has" in exp:
        miss = [t for t in exp["tasks_has"] if t not in task_ids]
        checks["tasks"] = (len(miss) == 0)
        if miss:
            reasons.append(f"tasks miss: {miss}")
    elif "tasks_min" in exp:
        checks["tasks"] = len(task_ids) >= exp["tasks_min"]
        if not checks["tasks"]:
            reasons.append(f"tasks_min: got {len(task_ids)}")

    # ambiguous
    if "ambiguous" in exp:
        amb = meta.get("ambiguity", {}) or {}
        checks["ambiguous"] = bool(amb.get("is_ambiguous")) == exp["ambiguous"]

    # source, output_format
    if "source" in exp:
        checks["source"] = (targets.get("source") == exp["source"])
    if "output_format" in exp:
        checks["output_format"] = (goal.get("output_format") == exp["output_format"])

    # E2E: response 존재 + format != error
    has_response = bool(resp and resp.get("text"))
    not_error = resp.get("format") != "error"
    checks["e2e"] = has_response and not_error

    # Execution completed
    exec_todos = exec_r.get("todos", {}) or {}
    completed = sum(1 for r in exec_todos.values() if r.get("status") == "completed")
    total_todos = len((plan.get("todos") or []))

    all_pass = all(v for v in checks.values() if v is not None)

    return {
        "checks": checks,
        "reasons": reasons,
        "all_pass": all_pass,
        "completed_todos": completed,
        "total_todos": total_todos,
        "response_format": resp.get("format", "?"),
        "response_text_preview": (resp.get("text") or "")[:100],
    }


# ─── 실행 ───

async def run_one(q: dict, graph) -> dict:
    t0 = perf_counter()
    session_id = f"cmp_{q['id']}_{uuid.uuid4().hex[:4]}"
    initial = {"user_input": q["q"], "language": "ko", "session_id": session_id}

    err = None
    state: dict = {}
    try:
        state = await graph.ainvoke(initial)
    except Exception as e:
        err = f"{type(e).__name__}: {e}"

    elapsed = (perf_counter() - t0) * 1000
    result = check_result(q, state) if not err else {
        "checks": {}, "reasons": [err], "all_pass": False,
        "completed_todos": 0, "total_todos": 0, "response_format": "error",
        "response_text_preview": "",
    }

    status = "✅" if result["all_pass"] else "❌"
    print(f"  [{q['id']}] {status} {q['q'][:45]:45s} "
          f"fmt={result['response_format']} todos={result['completed_todos']}/{result['total_todos']} "
          f"({elapsed:.0f}ms)")

    return {
        "id": q["id"],
        "level": q["level"],
        "query": q["q"],
        "all_pass": result["all_pass"],
        "checks": result["checks"],
        "reasons": result["reasons"],
        "completed_todos": result["completed_todos"],
        "total_todos": result["total_todos"],
        "response_format": result["response_format"],
        "response_text_preview": result["response_text_preview"],
        "duration_ms": round(elapsed, 1),
        "error": err,
    }


async def run_profile(profile_name: str, model_id: str) -> list[dict]:
    """한 모델 프로필로 10 쿼리 실행."""
    # monkey-patch 모든 레이어
    for layer in LAYER_CONFIGS:
        LAYER_CONFIGS[layer].model = model_id

    print(f"\n{'='*70}")
    print(f"모델: {profile_name} ({model_id})")
    print(f"{'='*70}")

    # 그래프 재컴파일 (모델 변경 반영)
    graph = build_graph()

    results = []
    for q in QUERIES:
        r = await run_one(q, graph)
        r["model"] = profile_name
        results.append(r)

    return results


def summarize(all_results: list[dict]) -> dict:
    """모델별 × 난이도별 요약."""
    summary = {}

    for model in PROFILES:
        model_results = [r for r in all_results if r["model"] == model]

        simple = [r for r in model_results if r["level"] == "simple"]
        complex_ = [r for r in model_results if r["level"] == "complex"]

        summary[model] = {
            "total": f"{sum(r['all_pass'] for r in model_results)}/{len(model_results)}",
            "simple": f"{sum(r['all_pass'] for r in simple)}/{len(simple)}",
            "complex": f"{sum(r['all_pass'] for r in complex_)}/{len(complex_)}",
            "avg_ms": round(sum(r["duration_ms"] for r in model_results) / len(model_results), 0),
            "avg_simple_ms": round(sum(r["duration_ms"] for r in simple) / len(simple), 0) if simple else 0,
            "avg_complex_ms": round(sum(r["duration_ms"] for r in complex_) / len(complex_), 0) if complex_ else 0,
        }

    return summary


async def main():
    print("Sprint 9 — 3 모델 × 2 난이도 성능 비교\n")
    print(f"모델: {list(PROFILES.keys())}")
    print(f"쿼리: 단순 5개 + 복잡 5개 = 10개 × 3 모델 = 30 E2E\n")

    t_start = perf_counter()
    all_results = []

    for profile_name, model_id in PROFILES.items():
        results = await run_profile(profile_name, model_id)
        all_results.extend(results)

    total_ms = (perf_counter() - t_start) * 1000
    summary = summarize(all_results)

    # 저장
    OUT_JSON = OUT_DIR / "sprint9_model_comparison_260417.json"
    OUT_MD = OUT_DIR / "sprint9_model_comparison_260417.md"

    OUT_JSON.write_text(
        json.dumps({"summary": summary, "results": all_results, "total_ms": round(total_ms, 1)},
                   ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )

    # MD
    lines = [
        "# Sprint 9 — 3 모델 × 2 난이도 성능 비교",
        "",
        f"> 실행일: 2026-04-17 | 총 시간: {total_ms/1000:.1f}초",
        "",
        "## 비교 결과 요약",
        "",
        "| 모델 | 전체 통과 | 단순 (5) | 복잡 (5) | 평균 지연 | 단순 지연 | 복잡 지연 |",
        "|---|---|---|---|---|---|---|",
    ]
    for model, s in summary.items():
        lines.append(
            f"| {model} | {s['total']} | {s['simple']} | {s['complex']} | "
            f"{s['avg_ms']:.0f}ms | {s['avg_simple_ms']:.0f}ms | {s['avg_complex_ms']:.0f}ms |"
        )

    # 실패 케이스
    failed = [r for r in all_results if not r["all_pass"]]
    if failed:
        lines += ["", f"## 실패 케이스 ({len(failed)}개)", "",
                  "| 모델 | ID | 쿼리 | 이유 |",
                  "|---|---|---|---|"]
        for r in failed:
            warn = "; ".join(r["reasons"]) if r["reasons"] else "e2e fail"
            lines.append(f"| {r['model']} | {r['id']} | {r['query'][:30]} | {warn[:60]} |")

    # 케이스별 상세
    lines += ["", "## 전체 상세", "",
              "| 모델 | ID | level | 쿼리 | 결과 | fmt | todos | 지연 |",
              "|---|---|---|---|---|---|---|---|"]
    for r in all_results:
        sign = "✅" if r["all_pass"] else "❌"
        lines.append(
            f"| {r['model']} | {r['id']} | {r['level']} | {r['query'][:25]} | "
            f"{sign} | {r['response_format']} | {r['completed_todos']}/{r['total_todos']} | {r['duration_ms']:.0f}ms |"
        )

    OUT_MD.write_text("\n".join(lines), encoding="utf-8")

    # 콘솔 요약
    print(f"\n{'='*70}")
    print(f"총 시간: {total_ms/1000:.1f}초")
    print(f"\n{'모델':20s} {'전체':8s} {'단순':8s} {'복잡':8s} {'평균ms':10s}")
    print("-" * 60)
    for model, s in summary.items():
        print(f"{model:20s} {s['total']:8s} {s['simple']:8s} {s['complex']:8s} {s['avg_ms']:10.0f}")

    print(f"\nJSON: {OUT_JSON}")
    print(f"MD:   {OUT_MD}")


if __name__ == "__main__":
    import platform
    if platform.system() == "Windows":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
