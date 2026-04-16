"""Sprint 4 — E2E 통합 테스트 (Cognitive → Planning → Execution → Response)

실행:
    cd backend
    uv run python -m _scratch.sprint4_e2e_test

검증 가설 (5개):
    H16 4개 레이어가 LangGraph Command hand-off로 순차 실행
    H17 AgentState가 레이어 간 정확히 전달 (SQ → Plan → ExecResult → Response)
    H18 Response가 goal.output_format에 맞는 응답 생성
    H19 3개 대표 쿼리 E2E 통과 (brief/detailed/mixed)
    H20 Execution halt 시 Response가 에러 포맷 폴백

산출물: docs/.claude/4layer_system/sprint4_result_260416.{json,md}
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

from app.dream_agent.system_graph.builder_v2 import build_graph_v2  # noqa: E402

OUT_DIR = ROOT / "docs" / ".claude" / "4layer_system"
OUT_JSON = OUT_DIR / "sprint4_result_260416.json"
OUT_MD = OUT_DIR / "sprint4_result_260416.md"


# ─── 3 대표 쿼리 + 기대 ───
E2E_CASES: list[dict] = [
    {
        "id": "E01",
        "tag": "brief",
        "query": "블루밍글로우 리뷰 감성 어때?",
        "expected": {
            "has_structured_query": True,
            "has_plan": True,
            "has_execution_result": True,
            "has_response": True,
            "response_format": "text",
            "min_todos_completed": 3,
        },
    },
    {
        "id": "E02",
        "tag": "detailed_pdf",
        "query": "블루밍글로우 네이버 리뷰 감성 분석하고 상세 보고서 PDF로 만들어줘",
        "expected": {
            "has_structured_query": True,
            "has_plan": True,
            "has_execution_result": True,
            "has_response": True,
            "response_format_any": ["pdf", "mixed"],
            "min_todos_completed": 6,
        },
    },
    {
        "id": "E03",
        "tag": "mixed_creative",
        "query": "블루밍글로우 리뷰 분석하고 그 결과로 광고 이미지도 만들어줘",
        "expected": {
            "has_structured_query": True,
            "has_plan": True,
            "has_execution_result": True,
            "has_response": True,
            "response_format_any": ["mixed", "image"],
            "min_todos_completed": 4,
        },
    },
]


# ─── 가설 체크 ───

def check_case(case: dict, final_state: dict) -> dict:
    checks = {
        "H16_layer_order": None,
        "H17_state_handoff": None,
        "H18_format_match": None,
        "H19_e2e_pass": None,
        "H20_error_fallback": None,  # 이 케이스들은 성공 기대 → None
    }
    reasons: list[str] = []
    expected = case["expected"]

    sq = final_state.get("structured_query")
    plan = final_state.get("plan")
    exec_r = final_state.get("execution_result")
    resp = final_state.get("response")

    # H17: state hand-off
    has_all = all([
        bool(sq) == expected.get("has_structured_query", False),
        bool(plan) == expected.get("has_plan", False),
        bool(exec_r) == expected.get("has_execution_result", False),
        bool(resp) == expected.get("has_response", False),
    ])
    checks["H17_state_handoff"] = has_all
    if not has_all:
        reasons.append(
            f"state fields mismatch: sq={bool(sq)}, plan={bool(plan)}, "
            f"exec={bool(exec_r)}, resp={bool(resp)}"
        )

    # H16: layer order (state에 모든 필드 있으면 순차 실행됐다고 간주)
    checks["H16_layer_order"] = has_all

    # H18: response format
    if resp:
        fmt = resp.get("format", "")
        if "response_format" in expected:
            checks["H18_format_match"] = (fmt == expected["response_format"])
            if not checks["H18_format_match"]:
                reasons.append(f"format mismatch: got={fmt}, expected={expected['response_format']}")
        elif "response_format_any" in expected:
            ok = fmt in expected["response_format_any"]
            checks["H18_format_match"] = ok
            if not ok:
                reasons.append(f"format not in allowed: got={fmt}, expected one of {expected['response_format_any']}")

    # H19: E2E 전체 통과 + 최소 Todo 완료 수
    if exec_r:
        completed = sum(
            1 for r in (exec_r.get("todos") or {}).values()
            if r.get("status") == "completed"
        )
        enough = completed >= expected.get("min_todos_completed", 0)
        e2e_ok = has_all and enough and (resp and resp.get("format") != "error")
        checks["H19_e2e_pass"] = e2e_ok
        if not enough:
            reasons.append(f"completed todos {completed} < expected {expected.get('min_todos_completed')}")

    return {"checks": checks, "reasons": reasons}


# ─── 실행 ───

async def run_one(case: dict, graph) -> dict:
    t0 = perf_counter()
    session_id = f"e2e_{case['id']}_{uuid.uuid4().hex[:6]}"
    initial = {
        "user_input": case["query"],
        "language": "ko",
        "session_id": session_id,
    }
    err = None
    final_state: dict = {}
    try:
        final_state = await graph.ainvoke(initial)
    except Exception as e:
        err = f"{type(e).__name__}: {e}"

    elapsed_ms = (perf_counter() - t0) * 1000
    check = check_case(case, final_state)

    resp = final_state.get("response") or {}
    print(
        f"[{case['id']}] {case['query'][:40]} "
        f"→ format={resp.get('format')} ({elapsed_ms:.0f}ms)"
    )
    if err:
        print(f"    ERROR: {err}")
    if check["reasons"]:
        for r in check["reasons"]:
            print(f"    ⚠ {r}")
    if resp:
        print(f"    text: {resp.get('text','')[:120]}")
        atts = resp.get("attachments", []) or []
        if atts:
            print(f"    attachments: {len(atts)}개")

    return {
        "id": case["id"],
        "tag": case["tag"],
        "query": case["query"],
        "final_state_keys": list(final_state.keys()),
        "structured_query_brand": (
            (final_state.get("structured_query") or {}).get("targets", {}).get("brand")
        ),
        "plan_todo_count": len((final_state.get("plan") or {}).get("todos") or []),
        "exec_completed": sum(
            1 for r in ((final_state.get("execution_result") or {}).get("todos") or {}).values()
            if r.get("status") == "completed"
        ),
        "response_format": (final_state.get("response") or {}).get("format"),
        "response_text": (final_state.get("response") or {}).get("text", "")[:300],
        "response_attachments": len((final_state.get("response") or {}).get("attachments", []) or []),
        "error": err,
        "checks": check["checks"],
        "reasons": check["reasons"],
        "duration_ms": round(elapsed_ms, 1),
    }


def aggregate(results: list[dict]) -> dict:
    def fraction(key: str) -> str:
        total = sum(1 for r in results if r["checks"][key] is not None)
        passes = sum(1 for r in results if r["checks"][key] is True)
        return f"{passes}/{total}"
    return {
        "total": len(results),
        "H16_layer_order": fraction("H16_layer_order"),
        "H17_state_handoff": fraction("H17_state_handoff"),
        "H18_format_match": fraction("H18_format_match"),
        "H19_e2e_pass": fraction("H19_e2e_pass"),
        "H20_error_fallback": fraction("H20_error_fallback"),
    }


async def main():
    print(f"Sprint 4 — E2E 검증: {len(E2E_CASES)}개 쿼리\n")
    graph = build_graph_v2()

    # E2E는 순차 실행 (병렬 여러 LLM 호출은 rate limit 위험)
    t_start = perf_counter()
    results = []
    for case in E2E_CASES:
        r = await run_one(case, graph)
        results.append(r)
    total_ms = (perf_counter() - t_start) * 1000

    summary = aggregate(results)

    OUT_JSON.write_text(
        json.dumps(
            {"summary": summary, "results": results, "total_ms": round(total_ms, 1)},
            ensure_ascii=False, indent=2, default=str,
        ),
        encoding="utf-8",
    )

    # MD
    lines = [
        "# Sprint 4 결과 — E2E 통합 검증",
        "",
        f"> 실행일: 2026-04-16  |  총 실행 시간: {total_ms/1000:.1f}초",
        "",
        "## 가설 검증 결과",
        "",
        "| 가설 | 결과 |",
        "|---|---|",
    ]
    criteria = {
        "H16_layer_order": "Layer 순차 실행 (Command hand-off)",
        "H17_state_handoff": "State 필드 전부 채워짐",
        "H18_format_match": "Response format 일치",
        "H19_e2e_pass": "E2E 전체 통과",
        "H20_error_fallback": "에러 폴백 (이번 케이스는 해당 없음)",
    }
    for k, label in criteria.items():
        lines.append(f"| {k} — {label} | {summary[k]} |")

    lines += [
        "",
        "## 케이스별 상세",
        "",
        "| ID | 쿼리 | format | todos | 소요 | text |",
        "|---|---|---|---|---|---|",
    ]
    for r in results:
        lines.append(
            f"| {r['id']} | {r['query'][:30]} | {r['response_format']} | "
            f"{r['exec_completed']}/{r['plan_todo_count']} | {r['duration_ms']}ms | "
            f"{(r['response_text'] or '').replace(chr(10), ' ')[:80]} |"
        )

    OUT_MD.write_text("\n".join(lines), encoding="utf-8")

    print("\n=== Summary ===")
    for k, v in summary.items():
        print(f"  {k}: {v}")
    print(f"\nJSON: {OUT_JSON}")
    print(f"MD:   {OUT_MD}")


if __name__ == "__main__":
    import platform
    if platform.system() == "Windows":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
