"""Sprint 7 — 50 쿼리 E2E 종합 검증

카테고리별 분포:
  A. Brief 분석 (8)
  B. Standard 분석 (8)
  C. Detailed 보고서 (8)
  D. 경쟁사/기간/다중 소스 (6)
  E. 크리에이티브 (6)
  F. 복합 의도 (4)
  G. 운영 (3)
  H. 엣지 케이스 (4)
  I. 영어/은어 (3)

각 쿼리에 대해 4개 레이어 결과를 체크:
  Cognitive: pydantic_ok / enum_ok / brand_ok / depth_ok / tasks_ok
  Planning:  plan_ok / dag_valid / team_ok / preprocess_chain / todos_nonempty
  Execution: all_final / no_failed / data_integrity
  Response:  format_match / text_nonempty / attachments_match

실행:
    cd backend
    uv run python -m _scratch.sprint7_e2e_50_test

산출물:
    docs/.claude/4layer_system/sprint7_result_260416.{json,md}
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

from app.dream_agent.schemas.structured_query import StructuredQuery, TaskType  # noqa: E402
from app.dream_agent.system_graph.builder import build_graph  # noqa: E402

OUT_DIR = ROOT / "docs" / ".claude" / "4layer_system"
OUT_JSON = OUT_DIR / "sprint7_result_260416.json"
OUT_MD = OUT_DIR / "sprint7_result_260416.md"

VALID_TASK_TYPES = {t.value for t in TaskType}
ANALYSIS_TASKS = {"sentiment_analysis", "keyword_extraction", "trend_analysis",
                  "competitor_comparison", "causal_analysis"}
REPORT_TASKS = {"insight_generation", "report_generation", "summary_generation"}
CREATIVE_TASKS = {"image_generation", "image_editing", "video_storyboard",
                  "copy_generation", "material_variation"}


# ─── 50 쿼리 ───
TEST_CASES: list[dict] = [
    # ═══ A. Brief 분석 (8) ═══
    {"id": "A1", "cat": "brief", "q": "블루밍글로우 리뷰 감성 어때?",
     "exp": {"brand": "블루밍글로우", "depth": "brief", "tasks_has": ["sentiment_analysis"]}},
    {"id": "A2", "cat": "brief", "q": "블루밍글로우 키워드만 뽑아줘",
     "exp": {"brand": "블루밍글로우", "depth": "brief", "tasks_has": ["keyword_extraction"]}},
    {"id": "A3", "cat": "brief", "q": "블루밍글로우 긍정 비율만",
     "exp": {"brand": "블루밍글로우", "depth": "brief", "tasks_has": ["sentiment_analysis"]}},
    {"id": "A4", "cat": "brief", "q": "블루밍글로우 평점 대체로 어때?",
     "exp": {"brand": "블루밍글로우", "depth": "brief"}},
    {"id": "A5", "cat": "brief", "q": "라네즈 간단히 감성만",
     "exp": {"brand": "라네즈", "depth": "brief", "tasks_has": ["sentiment_analysis"]}},
    {"id": "A6", "cat": "brief", "q": "블루밍글로우 반응 한 줄 요약",
     "exp": {"brand": "블루밍글로우", "depth": "brief"}},
    {"id": "A7", "cat": "brief", "q": "이 브랜드 부정 리뷰 몇 %?",
     "exp": {"depth": "brief", "tasks_has": ["sentiment_analysis"]}},
    {"id": "A8", "cat": "brief", "q": "블루밍글로우 상위 키워드 5개",
     "exp": {"brand": "블루밍글로우", "depth": "brief", "tasks_has": ["keyword_extraction"]}},

    # ═══ B. Standard 분석 (8) ═══
    {"id": "B1", "cat": "standard", "q": "블루밍글로우 리뷰 분석해줘",
     "exp": {"brand": "블루밍글로우", "depth": "standard"}},
    {"id": "B2", "cat": "standard", "q": "블루밍글로우 소비자 반응 파악해줘",
     "exp": {"brand": "블루밍글로우", "depth": "standard"}},
    {"id": "B3", "cat": "standard", "q": "블루밍글로우 감성이랑 키워드 같이 뽑아줘",
     "exp": {"brand": "블루밍글로우", "depth": "standard", "tasks_min": 2,
             "tasks_has": ["sentiment_analysis", "keyword_extraction"]}},
    {"id": "B4", "cat": "standard", "q": "블루밍글로우 리뷰 인사이트 도출",
     "exp": {"brand": "블루밍글로우", "depth": "standard"}},
    {"id": "B5", "cat": "standard", "q": "라네즈 워터뱅크 크림 분석",
     "exp": {"brand": "라네즈", "product_has": "워터뱅크", "depth": "standard"}},
    {"id": "B6", "cat": "standard", "q": "설화수 리뷰 진단",
     "exp": {"brand": "설화수", "depth": "standard"}},
    {"id": "B7", "cat": "standard", "q": "블루밍글로우 소비자 의견 정리",
     "exp": {"brand": "블루밍글로우", "depth": "standard"}},
    {"id": "B8", "cat": "standard", "q": "블루밍글로우 리뷰 주요 포인트",
     "exp": {"brand": "블루밍글로우", "depth": "standard"}},

    # ═══ C. Detailed 보고서 (8) ═══
    {"id": "C1", "cat": "detailed", "q": "블루밍글로우 네이버 리뷰 감성 분석하고 상세 보고서 PDF로 만들어줘",
     "exp": {"brand": "블루밍글로우", "source": "naver", "depth": "detailed",
             "output_format": "pdf", "tasks_has": ["sentiment_analysis", "report_generation"]}},
    {"id": "C2", "cat": "detailed", "q": "블루밍글로우 종합 분석 리포트",
     "exp": {"brand": "블루밍글로우", "depth": "detailed"}},
    {"id": "C3", "cat": "detailed", "q": "블루밍글로우 브랜드 진단 상세 리포트",
     "exp": {"brand": "블루밍글로우", "depth": "detailed"}},
    {"id": "C4", "cat": "detailed", "q": "라네즈 워터뱅크 크림 전체 분석 보고서",
     "exp": {"brand": "라네즈", "depth": "detailed"}},
    {"id": "C5", "cat": "detailed", "q": "블루밍글로우 심층 분석해서 마케팅 전략 도출",
     "exp": {"brand": "블루밍글로우", "depth": "detailed"}},
    {"id": "C6", "cat": "detailed", "q": "블루밍글로우 감성 + 키워드 + 인사이트 + 보고서 PDF",
     "exp": {"brand": "블루밍글로우", "depth": "detailed", "output_format": "pdf",
             "tasks_min": 3}},
    {"id": "C7", "cat": "detailed", "q": "블루밍글로우 모든 관점에서 분석한 최종 리포트",
     "exp": {"brand": "블루밍글로우", "depth": "detailed"}},
    {"id": "C8", "cat": "detailed", "q": "블루밍글로우 상세 트렌드 분석 보고서",
     "exp": {"brand": "블루밍글로우", "depth": "detailed",
             "tasks_has_any": [["trend_analysis"], ["report_generation"]]}},

    # ═══ D. 경쟁사/기간/다중 소스 (6) ═══
    {"id": "D1", "cat": "compare", "q": "블루밍글로우 vs 라네즈 리뷰 비교 분석",
     "exp": {"brand": "블루밍글로우", "competitors_has": "라네즈",
             "tasks_has": ["competitor_comparison"]}},
    {"id": "D2", "cat": "compare", "q": "블루밍글로우 vs 이니스프리 vs 라네즈 3사 비교",
     "exp": {"brand": "블루밍글로우", "tasks_has": ["competitor_comparison"]}},
    {"id": "D3", "cat": "period", "q": "블루밍글로우 지난 3개월 리뷰 트렌드",
     "exp": {"brand": "블루밍글로우", "period_has": "3",
             "tasks_has": ["trend_analysis"]}},
    {"id": "D4", "cat": "period", "q": "블루밍글로우 최근 1개월 감성 변화",
     "exp": {"brand": "블루밍글로우", "period_has": "1"}},
    {"id": "D5", "cat": "multi_source", "q": "블루밍글로우 네이버와 유튜브 리뷰 통합 분석",
     "exp": {"brand": "블루밍글로우"}},
    {"id": "D6", "cat": "multi_source", "q": "블루밍글로우 올리브영 리뷰 감성",
     "exp": {"brand": "블루밍글로우", "source": "oliveyoung",
             "tasks_has": ["sentiment_analysis"]}},

    # ═══ E. 크리에이티브 (6) ═══
    {"id": "E1", "cat": "creative", "q": "블루밍글로우 여름 광고 이미지 3종",
     "exp": {"brand": "블루밍글로우", "output_format": "image",
             "tasks_has": ["image_generation"]}},
    {"id": "E2", "cat": "creative", "q": "블루밍글로우 가을 시즌 인스타 썸네일 5개",
     "exp": {"brand": "블루밍글로우",
             "tasks_has_any": [["image_editing"], ["image_generation"]]}},
    {"id": "E3", "cat": "creative", "q": "블루밍글로우 15초 광고 영상 스토리보드",
     "exp": {"brand": "블루밍글로우", "tasks_has": ["video_storyboard"]}},
    {"id": "E4", "cat": "creative", "q": "블루밍글로우 여름 캠페인 슬로건 5개",
     "exp": {"brand": "블루밍글로우", "tasks_has": ["copy_generation"]}},
    {"id": "E5", "cat": "creative", "q": "블루밍글로우 30대 여성 타겟 광고 카피 3개",
     "exp": {"brand": "블루밍글로우", "tasks_has": ["copy_generation"]}},
    {"id": "E6", "cat": "creative", "q": "블루밍글로우 기존 광고 소재 베리에이션 5개",
     "exp": {"brand": "블루밍글로우", "tasks_has": ["material_variation"]}},

    # ═══ F. 복합 의도 (4) ═══
    {"id": "F1", "cat": "composite", "q": "블루밍글로우 리뷰 분석하고 그 결과로 광고 이미지도 만들어줘",
     "exp": {"brand": "블루밍글로우", "tasks_min": 2,
             "tasks_has_any": [["sentiment_analysis", "image_generation"],
                               ["insight_generation", "image_generation"]]}},
    {"id": "F2", "cat": "composite", "q": "블루밍글로우 감성 보고 영상 스토리보드 만들어",
     "exp": {"brand": "블루밍글로우", "tasks_has": ["video_storyboard"], "tasks_min": 2}},
    {"id": "F3", "cat": "composite", "q": "블루밍글로우 키워드 뽑아서 그걸로 슬로건 3개 만들어",
     "exp": {"brand": "블루밍글로우", "tasks_has": ["copy_generation"], "tasks_min": 2}},
    {"id": "F4", "cat": "composite", "q": "블루밍글로우 리뷰 분석 보고서 + 광고 이미지 3종",
     "exp": {"brand": "블루밍글로우", "tasks_min": 2}},

    # ═══ G. 운영 (3) ═══
    {"id": "G1", "cat": "ops", "q": "네이버 예산 줄이고 메타로 돌려",
     "exp": {"tasks_has_any": [["budget_optimization"]]}},
    {"id": "G2", "cat": "ops", "q": "블루밍글로우 캠페인 예산 재배분 제안",
     "exp": {"tasks_has_any": [["budget_optimization"]]}},
    {"id": "G3", "cat": "ops", "q": "CPC 최적화 어떻게 해?",
     "exp": {"tasks_has_any": [["factual_lookup"], ["budget_optimization"]]}},

    # ═══ H. 엣지 케이스 (4) ═══
    {"id": "H1", "cat": "edge", "q": "분석해줘",
     "exp": {"brand_null": True, "ambiguous": True}},
    {"id": "H2", "cat": "edge", "q": "ROAS가 뭐야?",
     "exp": {"tasks_has": ["factual_lookup"], "depth": "brief"}},
    {"id": "H3", "cat": "edge", "q": ".",
     "exp": {"brand_null": True, "ambiguous": True}},
    {"id": "H4", "cat": "edge", "q": "오늘 점심 뭐 먹지?",
     "exp": {"brand_null": True}},

    # ═══ I. 영어/은어 (3) ═══
    {"id": "I1", "cat": "english", "q": "Analyze Blooming Glow reviews on Naver",
     "exp": {"language": "en"}},
    {"id": "I2", "cat": "slang", "q": "메타 소재 다 탔어. ROAS도 터졌고. 빨리 손 봐야해",
     "exp": {"tasks_min": 1}},
    {"id": "I3", "cat": "slang", "q": "블루밍글로우 돈만 태우고 있어",
     "exp": {"brand": "블루밍글로우"}},
]


# ─── Layer별 체크 ───

def check_cognitive(exp: dict, sq_dict: dict | None) -> tuple[dict, list[str]]:
    checks = {"pydantic_ok": False, "enum_ok": False, "brand_ok": None,
              "depth_ok": None, "tasks_ok": None}
    reasons = []

    if not isinstance(sq_dict, dict):
        reasons.append("no structured_query")
        return checks, reasons

    try:
        sq = StructuredQuery.model_validate(sq_dict)
        checks["pydantic_ok"] = True
    except Exception as e:
        reasons.append(f"pydantic: {e}")
        return checks, reasons

    targets = sq_dict.get("targets", {}) or {}
    goal = sq_dict.get("goal", {}) or {}
    tasks = sq_dict.get("tasks", []) or []
    meta = sq_dict.get("meta", {}) or {}
    task_ids = [t.get("id") for t in tasks if isinstance(t, dict)]

    # enum
    invalid = [t for t in task_ids if t and t not in VALID_TASK_TYPES]
    checks["enum_ok"] = (len(invalid) == 0)
    if invalid:
        reasons.append(f"invalid TaskType: {invalid}")

    # brand
    if "brand" in exp:
        ok = targets.get("brand") == exp["brand"]
        checks["brand_ok"] = ok
        if not ok:
            reasons.append(f"brand: got {targets.get('brand')} expected {exp['brand']}")
    elif "brand_null" in exp:
        ok = targets.get("brand") is None
        checks["brand_ok"] = ok
        if not ok:
            reasons.append(f"brand should be null, got {targets.get('brand')}")

    # depth
    if "depth" in exp:
        ok = goal.get("depth") == exp["depth"]
        checks["depth_ok"] = ok
        if not ok:
            reasons.append(f"depth: got {goal.get('depth')} expected {exp['depth']}")

    # tasks
    if "tasks_has" in exp:
        miss = [t for t in exp["tasks_has"] if t not in task_ids]
        checks["tasks_ok"] = (len(miss) == 0)
        if miss:
            reasons.append(f"tasks missing {miss} (got {task_ids})")
    elif "tasks_has_any" in exp:
        ok = any(all(t in task_ids for t in cand) for cand in exp["tasks_has_any"])
        checks["tasks_ok"] = ok
        if not ok:
            reasons.append(f"no tasks_any candidate")
    elif "tasks_min" in exp:
        ok = len(task_ids) >= exp["tasks_min"]
        checks["tasks_ok"] = ok
        if not ok:
            reasons.append(f"tasks_min {exp['tasks_min']}: got {len(task_ids)}")

    # soft
    if "product_has" in exp:
        ok = exp["product_has"] in str(targets.get("product") or "")
        if not ok:
            reasons.append(f"product missing {exp['product_has']}")
    if "competitors_has" in exp:
        comps = targets.get("competitors", []) or []
        if exp["competitors_has"] not in comps:
            reasons.append(f"competitors missing {exp['competitors_has']}")
    if "period_has" in exp:
        p = targets.get("period", {}) or {}
        raw = str(p.get("raw") or p.get("window") or "") if isinstance(p, dict) else ""
        if exp["period_has"] not in raw:
            reasons.append(f"period missing {exp['period_has']}")
    if "source" in exp:
        if targets.get("source") != exp["source"]:
            reasons.append(f"source: got {targets.get('source')} expected {exp['source']}")
    if "output_format" in exp:
        if goal.get("output_format") != exp["output_format"]:
            reasons.append(f"output_format: got {goal.get('output_format')}")
    if "ambiguous" in exp:
        amb = meta.get("ambiguity", {}) or {}
        if bool(amb.get("is_ambiguous")) != exp["ambiguous"]:
            reasons.append(f"ambiguous: got {amb.get('is_ambiguous')}")
    if "language" in exp:
        if meta.get("language") != exp["language"]:
            reasons.append(f"language: got {meta.get('language')}")

    return checks, reasons


def check_planning(sq_dict: dict | None, plan_dict: dict | None) -> tuple[dict, list[str]]:
    checks = {"plan_ok": False, "dag_valid": None, "team_ok": None,
              "preprocess_chain": None, "todos_nonempty": None}
    reasons = []

    if not isinstance(plan_dict, dict):
        reasons.append("no plan")
        return checks, reasons
    checks["plan_ok"] = True

    todos = plan_dict.get("todos", []) or []
    dag = plan_dict.get("dag", {}) or {}
    teams = set(plan_dict.get("teams_selected", []) or [])

    sq_tasks = [t.get("id") for t in (sq_dict.get("tasks", []) or []) if isinstance(t, dict)] if isinstance(sq_dict, dict) else []

    # todos_nonempty (tasks 있으면 todos도 있어야)
    if sq_tasks:
        # 단, factual_lookup만 있으면 todos 0 허용
        only_factual = all(t == "factual_lookup" for t in sq_tasks)
        if only_factual:
            checks["todos_nonempty"] = (len(todos) == 0)
        else:
            checks["todos_nonempty"] = (len(todos) > 0)
            if not checks["todos_nonempty"]:
                reasons.append("tasks exist but todos empty")
    else:
        checks["todos_nonempty"] = (len(todos) == 0)

    # DAG valid (순환 + 유효 참조)
    todo_ids = {t.get("id") for t in todos}
    invalid_deps = [f"{t.get('id')}→{dep}" for t in todos for dep in (t.get("depends_on") or []) if dep not in todo_ids]
    from app.dream_agent.planning.planner import detect_cycle
    cyc = detect_cycle(dag)
    checks["dag_valid"] = (len(invalid_deps) == 0 and cyc is None)
    if invalid_deps:
        reasons.append(f"invalid deps: {invalid_deps}")
    if cyc:
        reasons.append(f"cycle: {cyc}")

    # team_ok: 분석 계열이면 analysis_team, 크리에이티브면 creative_team
    needs_analysis = bool(set(sq_tasks) & (ANALYSIS_TASKS | REPORT_TASKS))
    needs_creative = bool(set(sq_tasks) & CREATIVE_TASKS)
    expected_teams = set()
    if needs_analysis:
        expected_teams.add("analysis_team")
    if needs_creative:
        expected_teams.add("creative_team")
    if expected_teams:
        missing = expected_teams - teams
        extra = teams - expected_teams - {"operations_team"}  # ops는 허용
        checks["team_ok"] = (len(missing) == 0)
        if missing:
            reasons.append(f"missing teams {missing}")
    elif sq_tasks and not todos:
        checks["team_ok"] = (len(teams) == 0)
    else:
        checks["team_ok"] = True  # 빈 tasks or 크리에이티브만

    # preprocess_chain: 분석 계열 있으면 format_normalizer + text_preprocessor 순서대로 포함
    if needs_analysis and todos:
        tools = [t.get("tool") for t in todos]
        has_format = "format_normalizer" in tools
        has_text = "text_preprocessor" in tools
        if has_format and has_text:
            # 순서 체크
            idx_f = tools.index("format_normalizer")
            idx_t = tools.index("text_preprocessor")
            checks["preprocess_chain"] = idx_f < idx_t
            if not checks["preprocess_chain"]:
                reasons.append(f"format_normalizer after text_preprocessor")
        else:
            checks["preprocess_chain"] = False
            reasons.append(f"preprocess chain incomplete (format={has_format}, text={has_text})")

    return checks, reasons


def check_execution(plan_dict: dict | None, exec_dict: dict | None) -> tuple[dict, list[str]]:
    checks = {"all_final": None, "no_failed": None, "data_integrity": None}
    reasons = []

    if not isinstance(exec_dict, dict):
        reasons.append("no execution_result")
        return checks, reasons

    exec_todos = exec_dict.get("todos", {}) or {}

    # 빈 plan이면 execution skip (OK)
    plan_todos = plan_dict.get("todos", []) if isinstance(plan_dict, dict) else []
    if not plan_todos:
        checks["all_final"] = True
        checks["no_failed"] = True
        checks["data_integrity"] = True
        return checks, reasons

    # all_final
    all_final = all(
        exec_todos.get(t.get("id"), {}).get("status") in {"completed", "failed", "skipped"}
        for t in plan_todos
    )
    checks["all_final"] = all_final
    if not all_final:
        missing = [t["id"] for t in plan_todos if exec_todos.get(t.get("id"), {}).get("status") not in {"completed", "failed", "skipped"}]
        reasons.append(f"not-final todos: {missing}")

    # no_failed
    failed = [tid for tid, r in exec_todos.items() if r.get("status") == "failed"]
    checks["no_failed"] = (len(failed) == 0)
    if failed:
        reasons.append(f"failed todos: {failed}")

    # data_integrity: text_preprocessor 있으면 data.before_count > 0 기대
    tp_results = [r for r in exec_todos.values() if r.get("tool") == "text_preprocessor"]
    if tp_results:
        has_data = any((r.get("data", {}) or {}).get("before_count", 0) > 0 for r in tp_results)
        checks["data_integrity"] = has_data
        if not has_data:
            reasons.append("text_preprocessor input=0 (data chain broken)")
    else:
        # preprocessor 없어도 OK (크리에이티브/factual)
        checks["data_integrity"] = True

    return checks, reasons


def check_response(sq_dict: dict | None, resp_dict: dict | None) -> tuple[dict, list[str]]:
    checks = {"format_match": None, "text_nonempty": None, "attachments_match": None}
    reasons = []

    if not isinstance(resp_dict, dict):
        reasons.append("no response")
        return checks, reasons

    fmt = resp_dict.get("format", "")
    text = resp_dict.get("text", "") or ""
    atts = resp_dict.get("attachments", []) or []

    # text_nonempty
    checks["text_nonempty"] = (len(text) > 0)
    if not checks["text_nonempty"]:
        reasons.append("response text empty")

    # format_match with goal.output_format
    goal = (sq_dict or {}).get("goal", {}) if isinstance(sq_dict, dict) else {}
    expected_fmt = goal.get("output_format")
    if expected_fmt:
        # error 폴백은 허용 (execution 실패 시)
        checks["format_match"] = (fmt == expected_fmt or fmt == "error")
        if not checks["format_match"]:
            reasons.append(f"format mismatch: got {fmt} expected {expected_fmt}")

    # attachments_match: pdf/image/video 요청 시 첨부 존재
    if expected_fmt in {"pdf", "image", "video", "mixed"}:
        checks["attachments_match"] = len(atts) > 0
        if not checks["attachments_match"]:
            reasons.append(f"{expected_fmt} but 0 attachments")
    else:
        checks["attachments_match"] = True  # N/A

    return checks, reasons


# ─── E2E 실행 ───

async def run_one(case: dict, graph) -> dict:
    t0 = perf_counter()
    session_id = f"e2e_{case['id']}_{uuid.uuid4().hex[:6]}"
    initial = {"user_input": case["q"], "language": "ko", "session_id": session_id}

    err = None
    final_state: dict = {}
    try:
        final_state = await graph.ainvoke(initial)
    except Exception as e:
        err = f"{type(e).__name__}: {e}"

    elapsed = (perf_counter() - t0) * 1000

    sq = final_state.get("structured_query") if not err else None
    plan = final_state.get("plan") if not err else None
    exec_r = final_state.get("execution_result") if not err else None
    resp = final_state.get("response") if not err else None

    cog_checks, cog_reasons = check_cognitive(case["exp"], sq)
    plan_checks, plan_reasons = check_planning(sq, plan)
    exec_checks, exec_reasons = check_execution(plan, exec_r)
    resp_checks, resp_reasons = check_response(sq, resp)

    # overall pass: 모든 레이어에서 중요 체크 통과
    cog_critical = [v for k, v in cog_checks.items() if v is not None]
    plan_critical = [v for k, v in plan_checks.items() if v is not None]
    exec_critical = [v for k, v in exec_checks.items() if v is not None]
    resp_critical = [v for k, v in resp_checks.items() if v is not None]
    all_checks = cog_critical + plan_critical + exec_critical + resp_critical
    overall_pass = (not err) and all(all_checks) if all_checks else False

    status = "✅" if overall_pass else "❌"
    n_todos = len((plan or {}).get("todos", []))
    completed = sum(1 for r in (exec_r or {}).get("todos", {}).values() if r.get("status") == "completed")
    fmt = (resp or {}).get("format", "?")
    print(f"[{case['id']}] {status} {case['cat']:10s} {case['q'][:40]:40s} "
          f"todos={n_todos} ok={completed} fmt={fmt} ({elapsed:.0f}ms)")
    if err:
        print(f"    💥 ERROR: {err}")

    return {
        "id": case["id"],
        "cat": case["cat"],
        "query": case["q"],
        "exp": case["exp"],
        "error": err,
        "overall_pass": overall_pass,
        "cog_checks": cog_checks,
        "cog_reasons": cog_reasons,
        "plan_checks": plan_checks,
        "plan_reasons": plan_reasons,
        "exec_checks": exec_checks,
        "exec_reasons": exec_reasons,
        "resp_checks": resp_checks,
        "resp_reasons": resp_reasons,
        "summary": {
            "brand": ((sq or {}).get("targets", {}) or {}).get("brand"),
            "depth": ((sq or {}).get("goal", {}) or {}).get("depth"),
            "tasks": [t.get("id") for t in ((sq or {}).get("tasks") or [])],
            "teams": (plan or {}).get("teams_selected", []),
            "todos_count": n_todos,
            "completed": completed,
            "response_format": fmt,
            "response_text_preview": ((resp or {}).get("text") or "")[:120],
        },
        "duration_ms": round(elapsed, 1),
    }


def aggregate(results: list[dict]) -> dict:
    n = len(results)
    def layer_rate(layer_key: str, check_name: str) -> str:
        total = sum(1 for r in results if r[layer_key].get(check_name) is not None)
        pas = sum(1 for r in results if r[layer_key].get(check_name) is True)
        return f"{pas}/{total}" if total else "N/A"

    categories: dict[str, list[dict]] = {}
    for r in results:
        categories.setdefault(r["cat"], []).append(r)

    return {
        "total": n,
        "overall_pass": f"{sum(1 for r in results if r['overall_pass'])}/{n}",
        "errors": sum(1 for r in results if r["error"]),
        "cognitive": {
            "pydantic_ok": layer_rate("cog_checks", "pydantic_ok"),
            "enum_ok": layer_rate("cog_checks", "enum_ok"),
            "brand_ok": layer_rate("cog_checks", "brand_ok"),
            "depth_ok": layer_rate("cog_checks", "depth_ok"),
            "tasks_ok": layer_rate("cog_checks", "tasks_ok"),
        },
        "planning": {
            "plan_ok": layer_rate("plan_checks", "plan_ok"),
            "dag_valid": layer_rate("plan_checks", "dag_valid"),
            "team_ok": layer_rate("plan_checks", "team_ok"),
            "preprocess_chain": layer_rate("plan_checks", "preprocess_chain"),
            "todos_nonempty": layer_rate("plan_checks", "todos_nonempty"),
        },
        "execution": {
            "all_final": layer_rate("exec_checks", "all_final"),
            "no_failed": layer_rate("exec_checks", "no_failed"),
            "data_integrity": layer_rate("exec_checks", "data_integrity"),
        },
        "response": {
            "format_match": layer_rate("resp_checks", "format_match"),
            "text_nonempty": layer_rate("resp_checks", "text_nonempty"),
            "attachments_match": layer_rate("resp_checks", "attachments_match"),
        },
        "by_category": {
            cat: f"{sum(1 for r in rs if r['overall_pass'])}/{len(rs)}"
            for cat, rs in categories.items()
        },
        "avg_duration_ms": round(sum(r["duration_ms"] for r in results) / n, 1),
    }


async def main():
    print(f"Sprint 7 — 50 쿼리 E2E 종합 검증 시작\n")
    graph = build_graph()

    SEM = asyncio.Semaphore(3)

    async def guarded(case):
        async with SEM:
            return await run_one(case, graph)

    t_start = perf_counter()
    results = await asyncio.gather(*[guarded(c) for c in TEST_CASES])
    total_ms = (perf_counter() - t_start) * 1000

    summary = aggregate(results)

    # 저장
    OUT_JSON.write_text(
        json.dumps({"summary": summary, "results": results, "total_ms": round(total_ms, 1)},
                   ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )

    # MD
    lines = [
        "# Sprint 7 결과 — 50 쿼리 E2E 종합 검증",
        "",
        f"> 실행일: 2026-04-16 | 총 시간: {total_ms/1000:.1f}초 (평균 {summary['avg_duration_ms']}ms/쿼리)",
        "",
        "## 전체 요약",
        "",
        f"- **전체 통과**: {summary['overall_pass']}",
        f"- **에러**: {summary['errors']}/{summary['total']}",
        "",
        "## Layer별 합격률",
        "",
        "### Cognitive",
        "| 체크 | 결과 |",
        "|---|---|",
    ]
    for k, v in summary["cognitive"].items():
        lines.append(f"| {k} | {v} |")

    lines += ["", "### Planning", "| 체크 | 결과 |", "|---|---|"]
    for k, v in summary["planning"].items():
        lines.append(f"| {k} | {v} |")

    lines += ["", "### Execution", "| 체크 | 결과 |", "|---|---|"]
    for k, v in summary["execution"].items():
        lines.append(f"| {k} | {v} |")

    lines += ["", "### Response", "| 체크 | 결과 |", "|---|---|"]
    for k, v in summary["response"].items():
        lines.append(f"| {k} | {v} |")

    lines += ["", "## 카테고리별 합격률", "", "| 카테고리 | 통과 |", "|---|---|"]
    for cat, rate in summary["by_category"].items():
        lines.append(f"| {cat} | {rate} |")

    # 실패 케이스 상세
    failed = [r for r in results if not r["overall_pass"]]
    if failed:
        lines += ["", f"## 실패 케이스 ({len(failed)}개)", "",
                  "| ID | cat | 쿼리 | Cog실패 | Plan실패 | Exec실패 | Resp실패 |",
                  "|---|---|---|---|---|---|---|"]
        for r in failed:
            cog_fail = "; ".join(r["cog_reasons"]) or "-"
            plan_fail = "; ".join(r["plan_reasons"]) or "-"
            exec_fail = "; ".join(r["exec_reasons"]) or "-"
            resp_fail = "; ".join(r["resp_reasons"]) or "-"
            lines.append(
                f"| {r['id']} | {r['cat']} | {r['query'][:30]} | "
                f"{cog_fail[:50]} | {plan_fail[:50]} | {exec_fail[:50]} | {resp_fail[:50]} |"
            )

    # 성공 케이스 샘플
    passed = [r for r in results if r["overall_pass"]]
    if passed:
        lines += ["", f"## 성공 케이스 대표 샘플 (처음 10)", "",
                  "| ID | cat | 쿼리 | brand | depth | tasks | teams | todos | fmt | text(preview) |",
                  "|---|---|---|---|---|---|---|---|---|---|"]
        for r in passed[:10]:
            s = r["summary"]
            lines.append(
                f"| {r['id']} | {r['cat']} | {r['query'][:25]} | {s['brand']} | {s['depth']} | "
                f"{','.join(s['tasks'][:3])} | {','.join(s['teams'])} | "
                f"{s['completed']}/{s['todos_count']} | {s['response_format']} | "
                f"{s['response_text_preview'][:50]} |"
            )

    OUT_MD.write_text("\n".join(lines), encoding="utf-8")

    print(f"\n=== 전체 요약 ===")
    print(f"전체 통과: {summary['overall_pass']}")
    print(f"에러: {summary['errors']}/{summary['total']}")
    print(f"평균 {summary['avg_duration_ms']}ms/쿼리, 총 {total_ms/1000:.1f}초")
    print(f"\n=== 레이어별 ===")
    for layer in ["cognitive", "planning", "execution", "response"]:
        print(f"[{layer}]")
        for k, v in summary[layer].items():
            print(f"  {k}: {v}")
    print(f"\n=== 카테고리별 ===")
    for cat, rate in summary["by_category"].items():
        print(f"  {cat}: {rate}")
    print(f"\nJSON: {OUT_JSON}")
    print(f"MD:   {OUT_MD}")


if __name__ == "__main__":
    import platform
    if platform.system() == "Windows":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
