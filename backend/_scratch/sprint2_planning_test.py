"""Sprint 2 — Planning 최소 구현 검증 (StructuredQuery → Plan)

실행:
    cd backend
    uv run python -m _scratch.sprint2_planning_test

산출물:
    docs/.claude/4layer_system/sprint2_result_260416.json
    docs/.claude/4layer_system/sprint2_result_260416.md

검증 가설 (5개):
    H6  LLM이 Task → Team 매핑 정확 (10/10)
    H7  Agent 선택 + 암묵적 선행 삽입 (9/10+)
    H8  DAG 논리적 정확 (10/10, 순환 0)
    H9  depth별 체인 길이 차등 (brief≤3, detailed≥5, 5개 중 4+)
    H10 source=unknown 시 default naver 주입 (해당 케이스 전부)

입력: Sprint 1 결과 JSON의 structured_query 10개를 그대로 재사용.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from time import perf_counter

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

from app.dream_agent.planning.planner import Planner, detect_cycle  # noqa: E402
from app.dream_agent.schemas.structured_query import StructuredQuery  # noqa: E402


# Sprint 1 결과 경로
SPRINT1_JSON = ROOT / "docs" / ".claude" / "4layer_system" / "sprint1_result_260416.json"

# 출력
OUT_DIR = ROOT / "docs" / ".claude" / "4layer_system"
OUT_JSON = OUT_DIR / "sprint2_result_260416.json"
OUT_MD = OUT_DIR / "sprint2_result_260416.md"


# ─── Task 계열 분류 (가설 체크용) ───

ANALYSIS_TASKS = {
    "sentiment_analysis", "keyword_extraction", "trend_analysis",
    "competitor_comparison", "causal_analysis",
}
REPORT_TASKS = {"insight_generation", "report_generation", "summary_generation"}
CREATIVE_TASKS = {
    "image_generation", "image_editing", "video_storyboard",
    "copy_generation", "material_variation",
}


def task_requires_data(task_ids: list[str]) -> bool:
    return bool(set(task_ids) & (ANALYSIS_TASKS | REPORT_TASKS))


def expected_teams(task_ids: list[str]) -> set[str]:
    teams: set[str] = set()
    if task_requires_data(task_ids):
        teams.add("analysis_team")
    if set(task_ids) & CREATIVE_TASKS:
        teams.add("creative_team")
    return teams


# ─── 가설 체크 ───

def check_plan(sq: StructuredQuery, plan_dict: dict | None, issues: list[str]) -> dict:
    """한 케이스 가설 체크"""
    checks: dict[str, bool | None] = {
        "H6_team": None,
        "H7_agent": None,
        "H8_dag": None,
        "H9_depth_len": None,
        "H10_source_default": None,
    }
    reasons: list[str] = []

    if plan_dict is None:
        reasons.append("plan is None (parse or call failed)")
        for issue in issues:
            reasons.append(issue)
        return {"checks": checks, "reasons": reasons}

    todos = plan_dict.get("todos", []) or []
    teams_selected = set(plan_dict.get("teams_selected", []) or [])
    dag = plan_dict.get("dag", {}) or {}

    task_ids_in_sq = [t.id.value if hasattr(t.id, "value") else str(t.id) for t in sq.tasks]
    task_ids_in_todos = [t.get("task_type") for t in todos]

    # H6: Team 매핑
    expected = expected_teams(task_ids_in_sq)
    if not task_ids_in_sq:
        # 빈 tasks면 teams_selected도 비어있어야 함
        checks["H6_team"] = (len(teams_selected) == 0)
        if not checks["H6_team"]:
            reasons.append(f"empty tasks but teams selected: {teams_selected}")
    else:
        # 기대 팀이 전부 포함되어야 하고, 예상 외 팀은 없어야
        missing_teams = expected - teams_selected
        extra_teams = teams_selected - expected
        checks["H6_team"] = (len(missing_teams) == 0 and len(extra_teams) == 0)
        if missing_teams:
            reasons.append(f"missing teams: {missing_teams}")
        if extra_teams:
            reasons.append(f"extra teams: {extra_teams}")

    # H7: Agent + 암묵적 선행
    if task_ids_in_sq and task_requires_data(task_ids_in_sq):
        has_collection = any(t.get("agent") == "collection_agent" for t in todos)
        has_preproc = any(t.get("agent") == "preprocessing_agent" for t in todos)
        checks["H7_agent"] = has_collection and has_preproc
        if not has_collection:
            reasons.append("missing collection_agent todo (analysis chain prerequisite)")
        if not has_preproc:
            reasons.append("missing preprocessing_agent todo (analysis chain prerequisite)")
    elif not task_ids_in_sq:
        # 빈 tasks → todos도 비어야
        checks["H7_agent"] = (len(todos) == 0)
        if todos:
            reasons.append(f"empty tasks but todos generated: {len(todos)}")
    else:
        # 크리에이티브만인 경우 — collection/preproc 불필요
        checks["H7_agent"] = True

    # H8: DAG 순환 + 유효성
    todo_ids = {t.get("id") for t in todos}
    invalid_deps = []
    for t in todos:
        for dep in t.get("depends_on", []) or []:
            if dep not in todo_ids:
                invalid_deps.append(f"{t.get('id')}→{dep}")
    cyc = detect_cycle(dag)
    checks["H8_dag"] = (len(invalid_deps) == 0 and cyc is None)
    if invalid_deps:
        reasons.append(f"invalid depends_on: {invalid_deps}")
    if cyc:
        reasons.append(f"cycle: {cyc}")

    # H9: depth별 체인 길이
    # Sprint 6: format_normalizer + text_preprocessor 2단계가 preprocessing 필수 →
    # brief 분석 체인 최소 길이가 4 (collect + format + text + analyzer).
    depth = sq.goal.depth.value if hasattr(sq.goal.depth, "value") else sq.goal.depth
    n_todos = len(todos)
    if task_ids_in_sq:  # 빈 tasks는 스킵
        if depth == "brief":
            checks["H9_depth_len"] = (n_todos <= 4) if task_requires_data(task_ids_in_sq) else (n_todos <= 2)
            if not checks["H9_depth_len"]:
                reasons.append(f"brief but {n_todos} todos")
        elif depth == "detailed":
            checks["H9_depth_len"] = (n_todos >= 6) if task_requires_data(task_ids_in_sq) else (n_todos >= 1)
            if not checks["H9_depth_len"]:
                reasons.append(f"detailed but only {n_todos} todos")
        # standard는 측정 대상 아님

    # H10: source default
    src = sq.targets.source.value if hasattr(sq.targets.source, "value") else sq.targets.source
    if src == "unknown" and task_requires_data(task_ids_in_sq):
        # collection todo가 있는지, 있다면 naver_collector인지
        collection_tools = [
            t.get("tool") for t in todos if t.get("agent") == "collection_agent"
        ]
        has_naver_default = any(t == "naver_collector" for t in collection_tools)
        checks["H10_source_default"] = has_naver_default
        if not has_naver_default:
            reasons.append(f"source=unknown + 분석 계열인데 naver default 주입 X: got {collection_tools}")

    return {"checks": checks, "reasons": reasons}


# ─── 실행 ───

def load_sprint1_queries() -> list[dict]:
    """Sprint 1 결과에서 각 케이스의 structured_query 추출"""
    data = json.loads(SPRINT1_JSON.read_text(encoding="utf-8"))
    results = data.get("results", [])
    out = []
    for r in results:
        if r.get("error") or not r.get("pydantic_ok"):
            continue
        raw = r.get("raw_result")
        if not isinstance(raw, dict):
            continue
        try:
            sq = StructuredQuery.model_validate(raw)
            out.append({
                "id": r["id"],
                "query": r["query"],
                "tag": r["tag"],
                "sq": sq,
            })
        except Exception as e:
            print(f"[skip {r['id']}] parse fail: {e}")
    return out


async def run_one(case: dict, planner: Planner) -> dict:
    t0 = perf_counter()
    plan, issues = await planner.plan(case["sq"])
    elapsed_ms = (perf_counter() - t0) * 1000

    plan_dict = plan.model_dump(mode="json") if plan is not None else None
    check = check_plan(case["sq"], plan_dict, issues)

    n_todos = len(plan.todos) if plan else 0
    teams = plan.teams_selected if plan else []
    print(f"[{case['id']}] {case['query'][:40]}")
    print(f"  → teams={teams} todos={n_todos} ({elapsed_ms:.0f}ms)")
    if check["reasons"]:
        for r in check["reasons"]:
            print(f"    ⚠ {r}")

    return {
        "id": case["id"],
        "query": case["query"],
        "tag": case["tag"],
        "structured_query": case["sq"].model_dump(mode="json"),
        "plan": plan_dict,
        "issues": issues,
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
        "H6_team": fraction("H6_team"),
        "H7_agent": fraction("H7_agent"),
        "H8_dag": fraction("H8_dag"),
        "H9_depth_len": fraction("H9_depth_len"),
        "H10_source_default": fraction("H10_source_default"),
    }


async def main():
    cases = load_sprint1_queries()
    print(f"Sprint 2 — Planning 검증: {len(cases)}개 케이스 (Sprint 1 재활용)\n")

    planner = Planner()
    SEM = asyncio.Semaphore(3)

    async def guarded(case):
        async with SEM:
            return await run_one(case, planner)

    t_start = perf_counter()
    results = await asyncio.gather(*[guarded(c) for c in cases])
    total_ms = (perf_counter() - t_start) * 1000

    summary = aggregate(results)

    # JSON 저장
    OUT_JSON.write_text(
        json.dumps(
            {"summary": summary, "results": results, "total_ms": round(total_ms, 1)},
            ensure_ascii=False,
            indent=2,
            default=str,
        ),
        encoding="utf-8",
    )

    # Markdown 요약
    lines = [
        "# Sprint 2 결과 — Planning 최소 구현 검증",
        "",
        f"> 실행일: 2026-04-16  |  총 실행 시간: {total_ms/1000:.1f}초",
        "",
        "## 가설 검증 결과",
        "",
        "| 가설 | 기준 | 결과 | 합격? |",
        "|---|---|---|---|",
    ]
    criteria = {
        "H6_team": ("Task→Team 매핑", "10/10"),
        "H7_agent": ("Agent+선행 삽입", "9/10+"),
        "H8_dag": ("DAG 유효·비순환", "10/10"),
        "H9_depth_len": ("depth별 체인 길이", "5 중 4+"),
        "H10_source_default": ("source default 주입", "해당 전부"),
    }
    pass_thresholds = {
        "H6_team": lambda p, t: p == t and t > 0,
        "H7_agent": lambda p, t: (p / t) >= 0.9 if t else False,
        "H8_dag": lambda p, t: p == t and t > 0,
        "H9_depth_len": lambda p, t: p >= 4 if t >= 5 else (p == t),
        "H10_source_default": lambda p, t: p == t if t > 0 else True,
    }
    for k, (label, crit) in criteria.items():
        val = summary[k]
        p, t = val.split("/")
        p, t = int(p), int(t)
        ok = pass_thresholds[k](p, t)
        lines.append(f"| {k} | {label} | {val} | {'✅' if ok else '❌'} |")

    lines += [
        "",
        "## 케이스별 상세",
        "",
        "| ID | 쿼리 | 팀 | Todo 수 | 경고 |",
        "|---|---|---|---|---|",
    ]
    for r in results:
        plan = r.get("plan") or {}
        teams = plan.get("teams_selected", [])
        n_todos = len(plan.get("todos", []))
        warn = "; ".join(r["reasons"]) if r["reasons"] else "—"
        lines.append(
            f"| {r['id']} | {r['query'][:35]} | {','.join(teams)} | {n_todos} | {warn} |"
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
