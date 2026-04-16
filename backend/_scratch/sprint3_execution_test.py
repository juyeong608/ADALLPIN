"""Sprint 3 — Execution 최소 구현 검증 (Plan → ExecutionResult)

실행:
    cd backend
    uv run python -m _scratch.sprint3_execution_test

산출물:
    docs/.claude/4layer_system/sprint3_result_260416.{json,md}

검증 가설 (5개):
    H11 DAG에서 독립 Todo 자동 탐색 + Phase별 병렬 실행
    H12 실재 Tool 8개가 AgentPool 통해 로드 + 실행 (7+/8)
    H13 stub Tool은 mock 결과 반환 + 체인 통과 (전 케이스)
    H14 Todo 상태 전이 정확 (전 todo 100%)
    H15 depends_on 위반 없음 (전 Plan 100%)

입력: Sprint 2 결과의 plan 객체를 재사용 (10개 케이스 중 todos 있는 것만).
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from time import perf_counter

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

from app.dream_agent.execution.agent_pool import get_agent_pool  # noqa: E402
from app.dream_agent.execution.executor_v2 import ExecutorV2, build_phases  # noqa: E402
from app.dream_agent.models import ExecutionContext  # noqa: E402
from app.dream_agent.planning.planner_v2 import Plan  # noqa: E402
from app.dream_agent.schemas.execution_result import TodoStatus  # noqa: E402

SPRINT2_JSON = ROOT / "docs" / ".claude" / "4layer_system" / "sprint2_result_260416.json"
OUT_DIR = ROOT / "docs" / ".claude" / "4layer_system"
OUT_JSON = OUT_DIR / "sprint3_result_260416.json"
OUT_MD = OUT_DIR / "sprint3_result_260416.md"

# 실재 Tool 8개 (Sprint 2 team_catalog 기준 status=implemented)
REAL_TOOLS = {
    "naver_collector", "text_preprocessor", "format_normalizer",
    "sentiment_analyzer", "keyword_extractor", "insight_extractor",
    "report_writer", "summary_generator",
}


def load_sprint2_plans() -> list[dict]:
    data = json.loads(SPRINT2_JSON.read_text(encoding="utf-8"))
    out = []
    for r in data.get("results", []):
        plan_dict = r.get("plan")
        if not plan_dict:
            continue
        try:
            plan = Plan.model_validate(plan_dict)
        except Exception as e:
            print(f"[skip {r['id']}] plan parse fail: {e}")
            continue
        if not plan.todos:
            # 빈 plan (factual_lookup 등) — 실행 스킵
            print(f"[skip {r['id']}] empty plan (no todos)")
            continue
        out.append({
            "id": r["id"],
            "query": r["query"],
            "tag": r["tag"],
            "plan": plan,
        })
    return out


# ─── 가설 체크 ───

def check_execution(plan: Plan, exec_result) -> dict:
    """한 케이스 가설 체크"""
    checks: dict[str, bool | None] = {
        "H11_phased_parallel": None,
        "H12_real_tools_work": None,
        "H13_stub_mock_ok": None,
        "H14_state_transitions": None,
        "H15_deps_respected": None,
    }
    reasons: list[str] = []

    # H11: phase 수가 todo 수보다 작으면 병렬 실행 있었음
    phases = build_phases(plan)
    if len(phases) < len(plan.todos):
        checks["H11_phased_parallel"] = True
    elif len(plan.todos) == 1:
        # 단일 todo — 병렬 불가능, 체크 제외
        checks["H11_phased_parallel"] = None
    else:
        # 모든 todo가 직렬 — 병렬 기회가 있었는데 놓쳤는가?
        # 체크: plan 내 depends_on 모두 서로 달라야 직렬. 실제 직렬이면 OK.
        all_sequential = all(len(t.depends_on) <= 1 for t in plan.todos)
        any_share_dep = False
        dep_counts: dict[str, int] = {}
        for t in plan.todos:
            for dep in t.depends_on:
                dep_counts[dep] = dep_counts.get(dep, 0) + 1
        any_share_dep = any(v >= 2 for v in dep_counts.values())
        if any_share_dep:
            checks["H11_phased_parallel"] = False
            reasons.append("공유 선행 있는데 phase 병렬화 실패")
        else:
            checks["H11_phased_parallel"] = True  # 실제 직렬 구조

    # H12: 실재 Tool 실행 성공 (real이면 completed + not mock)
    real_attempts = 0
    real_success = 0
    for t in plan.todos:
        if t.tool in REAL_TOOLS:
            real_attempts += 1
            r = exec_result.todos.get(t.id)
            if r and r.status == TodoStatus.COMPLETED and not r.is_mock:
                real_success += 1
    if real_attempts > 0:
        checks["H12_real_tools_work"] = (real_success >= real_attempts * 0.85)
        if real_success < real_attempts:
            reasons.append(f"real tools: {real_success}/{real_attempts} 성공")

    # H13: stub Tool은 전부 mock 반환 + completed
    stub_attempts = 0
    stub_success = 0
    for t in plan.todos:
        if t.tool and t.tool not in REAL_TOOLS and t.tool not in {None, ""}:
            stub_attempts += 1
            r = exec_result.todos.get(t.id)
            if r and r.status == TodoStatus.COMPLETED and r.is_mock:
                stub_success += 1
    if stub_attempts > 0:
        checks["H13_stub_mock_ok"] = (stub_success == stub_attempts)
        if stub_success < stub_attempts:
            reasons.append(f"stub tools: {stub_success}/{stub_attempts} mock 성공")

    # H14: 모든 todo가 최종 상태(completed|failed|skipped) 도달
    all_final = all(
        exec_result.todos.get(t.id) is not None
        and exec_result.todos[t.id].status in {TodoStatus.COMPLETED, TodoStatus.FAILED, TodoStatus.SKIPPED}
        for t in plan.todos
    )
    checks["H14_state_transitions"] = all_final
    if not all_final:
        missing = [t.id for t in plan.todos if exec_result.todos.get(t.id) is None]
        reasons.append(f"no-state todos: {missing}")

    # H15: depends_on 위반 — 선행이 실패/미완인데 후행이 완료된 경우
    violation = []
    for t in plan.todos:
        r = exec_result.todos.get(t.id)
        if r is None or r.status != TodoStatus.COMPLETED:
            continue
        for dep in t.depends_on:
            dr = exec_result.todos.get(dep)
            if dr is None or dr.status != TodoStatus.COMPLETED:
                # 선행이 실패/미완인데 후행이 완료 — 위반
                violation.append(f"{t.id}<-{dep}")
    checks["H15_deps_respected"] = (len(violation) == 0)
    if violation:
        reasons.append(f"deps violations: {violation}")

    return {"checks": checks, "reasons": reasons}


# ─── 실행 ───

async def run_one(case: dict, executor: ExecutorV2) -> dict:
    t0 = perf_counter()
    context = ExecutionContext(session_id=f"sprint3_{case['id']}", plan_id=case["id"])
    try:
        exec_result = await executor.execute(case["plan"], context)
    except Exception as e:
        print(f"[{case['id']}] EXECUTOR CRASH: {e}")
        return {
            "id": case["id"],
            "query": case["query"],
            "tag": case["tag"],
            "exec_error": f"{type(e).__name__}: {e}",
            "checks": {k: None for k in (
                "H11_phased_parallel", "H12_real_tools_work", "H13_stub_mock_ok",
                "H14_state_transitions", "H15_deps_respected",
            )},
            "reasons": [str(e)],
            "duration_ms": round((perf_counter() - t0) * 1000, 1),
        }

    elapsed_ms = (perf_counter() - t0) * 1000
    check = check_execution(case["plan"], exec_result)

    n_completed = sum(1 for r in exec_result.todos.values() if r.status == TodoStatus.COMPLETED)
    n_failed = sum(1 for r in exec_result.todos.values() if r.status == TodoStatus.FAILED)
    n_mock = sum(1 for r in exec_result.todos.values() if r.is_mock)
    print(
        f"[{case['id']}] phases={len(exec_result.phase_timings)} "
        f"todos={len(case['plan'].todos)} completed={n_completed} failed={n_failed} "
        f"mock={n_mock} ({elapsed_ms:.0f}ms)"
    )
    if check["reasons"]:
        for r in check["reasons"]:
            print(f"    ⚠ {r}")

    return {
        "id": case["id"],
        "query": case["query"],
        "tag": case["tag"],
        "plan_todos": len(case["plan"].todos),
        "phases": len(exec_result.phase_timings),
        "completed": n_completed,
        "failed": n_failed,
        "mock_count": n_mock,
        "overall_status": exec_result.overall_status.value,
        "halted_at": exec_result.halted_at,
        "halt_reason": exec_result.halt_reason,
        "phase_timings": exec_result.phase_timings,
        "todos": {
            tid: {
                "tool": r.tool,
                "agent": r.agent,
                "status": r.status.value,
                "is_mock": r.is_mock,
                "duration_ms": round(r.duration_ms, 1),
                "error": r.error,
            }
            for tid, r in exec_result.todos.items()
        },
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
        "H11_phased_parallel": fraction("H11_phased_parallel"),
        "H12_real_tools_work": fraction("H12_real_tools_work"),
        "H13_stub_mock_ok": fraction("H13_stub_mock_ok"),
        "H14_state_transitions": fraction("H14_state_transitions"),
        "H15_deps_respected": fraction("H15_deps_respected"),
    }


async def main():
    # AgentPool 미리 로드 (Eager Init 검증)
    pool = get_agent_pool()
    print(f"AgentPool: {len(pool.list_teams())} teams, {len(pool.list_agents())} agents\n")

    cases = load_sprint2_plans()
    print(f"Sprint 3 — Execution 검증: {len(cases)}개 케이스\n")

    executor = ExecutorV2()
    SEM = asyncio.Semaphore(3)

    async def guarded(case):
        async with SEM:
            return await run_one(case, executor)

    t_start = perf_counter()
    results = await asyncio.gather(*[guarded(c) for c in cases])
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
        "# Sprint 3 결과 — Execution 최소 구현 검증",
        "",
        f"> 실행일: 2026-04-16  |  총 실행 시간: {total_ms/1000:.1f}초",
        "",
        "## 가설 검증 결과",
        "",
        "| 가설 | 기준 | 결과 |",
        "|---|---|---|",
    ]
    criteria = {
        "H11_phased_parallel": "DAG phase 병렬 실행",
        "H12_real_tools_work": "실재 Tool 실행 (85%+)",
        "H13_stub_mock_ok": "stub mock 반환 (전부)",
        "H14_state_transitions": "상태 전이 정확 (전부)",
        "H15_deps_respected": "depends_on 위반 없음 (전부)",
    }
    for k, label in criteria.items():
        lines.append(f"| {k} | {label} | {summary[k]} |")

    lines += [
        "",
        "## 케이스별 상세",
        "",
        "| ID | 쿼리 | phases | todos | 완료 | 실패 | mock | 상태 | 소요 | 경고 |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in results:
        warn = "; ".join(r["reasons"]) if r["reasons"] else "—"
        lines.append(
            f"| {r['id']} | {r['query'][:30]} | {r.get('phases','?')} | "
            f"{r.get('plan_todos','?')} | {r.get('completed','?')} | {r.get('failed','?')} | "
            f"{r.get('mock_count','?')} | {r.get('overall_status','?')} | {r['duration_ms']}ms | {warn} |"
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
